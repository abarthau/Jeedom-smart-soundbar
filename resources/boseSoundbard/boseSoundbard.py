#!/usr/bin/env python3
# This file is part of the Jeedom plugin boseSoundbar.
# Licensed under the GNU General Public License v3 or later.
"""
boseSoundbard - Jeedom daemon for Bose Smart Soundbars (600 / 900 / Ultra).

The soundbar exposes a local WebSocket API (wss://<ip>:8082, sub-protocol "eco2",
the one used by the Bose mobile app). Every request must carry a JWT issued by the
Bose cloud for the owner's account: the daemon obtains it once through pybose's
BoseAuth, stores it, and refreshes it before expiry. All control traffic is local.
"""

import argparse
import asyncio
import json
import logging
import os
import signal
import ssl
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import jwt
import requests
import websockets

LOG = logging.getLogger('boseSoundbard')

WS_PORT = 8082
WS_PATH = '/?product=Madrid-iOS:31019F02-F01F-4E73-B495-B96D33AD3664'
WS_SUBPROTOCOL = 'eco2'

# Jeedom logicalId -> soundbar resource (/audio/<name>)
AUDIO_SETTINGS = {
    'bass': 'bass',
    'treble': 'treble',
    'center': 'center',
    'subwoofer': 'subwooferGain',
    'surround': 'surround',
    'height': 'height',
}
AUDIO_BY_RESOURCE = {'/audio/' + res: lid for lid, res in AUDIO_SETTINGS.items()}

REFRESH_RESOURCES = [
    '/system/info',
    '/system/power/control',
    '/audio/volume',
    '/content/nowPlaying',
    '/system/sources',
    '/audio/mode',
    '/audio/format',
] + list(AUDIO_BY_RESOURCE.keys())

SUBSCRIBE_RESOURCES = REFRESH_RESOURCES + [
    '/system/productName',
    '/content/transportControl',
    '/content/playbackRequest',
    '/system/sources/status',
]

AUTH_RETRY_DELAY = 600  # seconds to wait after a failed Bose login, to avoid locking the account


class AuthError(Exception):
    pass


class BoseError(Exception):
    def __init__(self, status, message):
        super().__init__(f'{status} {message}')
        self.status = status


# --------------------------------------------------------------------------- #
# Jeedom callback                                                             #
# --------------------------------------------------------------------------- #

class Jeedom:
    """Sends JSON messages to core/php/jeeBoseSoundbar.php, in order, off the event loop."""

    def __init__(self, url, apikey):
        self.url = url
        self.apikey = apikey
        self.session = requests.Session()
        self.executor = ThreadPoolExecutor(max_workers=1)

    async def send(self, payload):
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(self.executor, self._post, payload)

    def _post(self, payload):
        try:
            r = self.session.post(self.url, params={'apikey': self.apikey}, json=payload, timeout=15)
            if r.status_code != 200:
                LOG.warning('Callback Jeedom : HTTP %s', r.status_code)
        except requests.RequestException as e:
            LOG.warning('Callback Jeedom impossible : %s', e)


# --------------------------------------------------------------------------- #
# Bose account token                                                          #
# --------------------------------------------------------------------------- #

class Auth:
    """Holds the Bose JWT used in every request header, backed by pybose.BoseAuth."""

    MARGIN = 300  # refresh when less than 5 minutes are left

    def __init__(self, datadir, jeedom):
        self.file = os.path.join(datadir, 'tokens.json')
        self.jeedom = jeedom
        self.email = None
        self.password = None
        self._ba = None
        self._token = None
        self._force = False
        self._fail_until = 0
        self._lock = asyncio.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1)

    def configure(self, email, password):
        """Returns True when the credentials changed."""
        if (email, password) == (self.email, self.password):
            return False
        self.email, self.password = email, password
        self._ba = None
        self._token = None
        self._fail_until = 0
        return True

    def invalidate(self):
        """The soundbar rejected the token: get a new one on next use."""
        self._token = None
        self._force = True

    @staticmethod
    def _remaining(token):
        try:
            return jwt.decode(token, options={'verify_signature': False}).get('exp', 0) - time.time()
        except jwt.PyJWTError:
            return 0

    async def token(self):
        async with self._lock:
            if self._token and self._remaining(self._token) > self.MARGIN:
                return self._token
            if not self.email or not self.password:
                raise AuthError('identifiants du compte Bose non configurés')
            if time.time() < self._fail_until:
                raise AuthError('connexion Bose en échec, nouvel essai dans %d s' % (self._fail_until - time.time()))
            loop = asyncio.get_running_loop()
            try:
                self._token = await loop.run_in_executor(self._executor, self._obtain)
            except Exception as e:  # pybose raises plain Exceptions
                self._fail_until = time.time() + AUTH_RETRY_DELAY
                LOG.error('Connexion au compte Bose impossible : %s', e)
                await self.jeedom.send({'type': 'auth_error', 'message': str(e)})
                raise AuthError(str(e))
            self._force = False
            LOG.info('Jeton Bose valide encore %d min', self._remaining(self._token) // 60)
            await self.jeedom.send({'type': 'auth_ok'})
            return self._token

    # Runs in a worker thread (pybose is synchronous)
    def _obtain(self):
        from pybose.BoseAuth import BoseAuth

        if self._ba is None:
            self._ba = BoseAuth()
            saved = self._load()
            if saved and saved.get('email') == self.email and saved.get('access_token'):
                self._ba.set_access_token(saved['access_token'], saved.get('refresh_token'), saved.get('bose_person_id'))
                if saved.get('azure_refresh_token'):
                    self._ba.set_azure_refresh_token(saved['azure_refresh_token'])
                LOG.debug('Jeton Bose rechargé depuis le disque')

        try:
            cached = self._ba.getCachedToken()
        except Exception:
            cached = None

        token = None
        if not self._force and cached and cached.get('access_token') and self._remaining(cached['access_token']) > self.MARGIN:
            token = cached
        elif cached and self._ba.get_azure_refresh_token():
            try:
                token = self._ba.do_token_refresh()
                LOG.info('Jeton Bose renouvelé')
            except Exception as e:
                LOG.warning('Renouvellement du jeton refusé (%s), nouvelle connexion au compte', e)

        if not token or not token.get('access_token'):
            LOG.info('Connexion au compte Bose')
            token = self._ba.getControlToken(self.email, self.password, forceNew=True)

        self._save(token)
        return token['access_token']

    def _load(self):
        try:
            with open(self.file, encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _save(self, token):
        data = {
            'email': self.email,
            'access_token': token.get('access_token'),
            'refresh_token': token.get('refresh_token'),
            'bose_person_id': token.get('bose_person_id'),
            'azure_refresh_token': self._ba.get_azure_refresh_token(),
        }
        tmp = self.file + '.tmp'
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
            json.dump(data, f)
        os.replace(tmp, self.file)


# --------------------------------------------------------------------------- #
# One soundbar                                                                #
# --------------------------------------------------------------------------- #

def _masked(msg):
    """Copy of a message without its JWT, for logging."""
    try:
        m = json.loads(json.dumps(msg))
        if isinstance(m.get('header'), dict) and m['header'].get('token'):
            m['header']['token'] = '***'
        return json.dumps(m, ensure_ascii=False)
    except (TypeError, ValueError):
        return '<message illisible>'


class Soundbar:

    def __init__(self, daemon, eq_id, host):
        self.d = daemon
        self.eq_id = eq_id
        self.host = host
        self.ws = None
        self.guid = ''
        self.req_id = 0
        self.pending = {}
        self.task = None
        self.connected = None
        self.unsupported = set()
        self.sent_ranges = {}
        self.sent_selects = {}

    @property
    def tag(self):
        return f'[{self.host}]'

    def start(self):
        self.task = asyncio.create_task(self._run())

    async def stop(self):
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        await self._set_connected(False)

    async def _set_connected(self, state):
        if state != self.connected:
            self.connected = state
            await self.d.jeedom.send({'type': 'update', 'eqLogic': self.eq_id, 'values': {'connected': 1 if state else 0}})

    async def _run(self):
        delay = 5
        while True:
            try:
                await self._session()
                delay = 5
            except asyncio.CancelledError:
                raise
            except AuthError as e:
                LOG.warning('%s %s', self.tag, e)
                delay = 60
            except Exception as e:
                LOG.warning('%s connexion perdue ou impossible : %s', self.tag, e)
            finally:
                self.ws = None
                for fut in self.pending.values():
                    if not fut.done():
                        fut.set_exception(ConnectionError('connexion fermée'))
                self.pending.clear()
            await self._set_connected(False)
            LOG.info('%s nouvelle tentative dans %d s', self.tag, delay)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 120)

    async def _session(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE  # the soundbar uses a self-signed certificate
        url = f'wss://{self.host}:{WS_PORT}{WS_PATH}'
        LOG.info('%s connexion à %s', self.tag, url)
        async with websockets.connect(url, subprotocols=[WS_SUBPROTOCOL], ssl=ctx, open_timeout=10,
                                      ping_interval=20, ping_timeout=20, max_size=8 * 2 ** 20) as ws:
            self.ws = ws
            reader = asyncio.create_task(self._reader(ws))
            try:
                # The soundbar announces its GUID in its first notifications
                for _ in range(50):
                    if self.guid or reader.done():
                        break
                    await asyncio.sleep(0.1)
                try:
                    await self.request('PUT', '/subscription',
                                       {'notifications': [{'resource': r, 'version': 1} for r in SUBSCRIBE_RESOURCES]},
                                       version=2)
                    LOG.info('%s abonné aux notifications', self.tag)
                except (BoseError, asyncio.TimeoutError) as e:
                    LOG.warning('%s abonnement refusé (%s), passage en interrogation périodique', self.tag, e)
                await self._set_connected(True)
                await self.refresh()
                while True:
                    done, _ = await asyncio.wait({reader}, timeout=self.d.poll)
                    if done:
                        reader.result()  # re-raises the reader's exception if any
                        raise ConnectionError('connexion fermée par la barre')
                    await self.refresh()
            finally:
                reader.cancel()

    async def _reader(self, ws):
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            header = msg.get('header') or {}
            if not self.guid and header.get('device'):
                self.guid = header['device']
                LOG.info('%s GUID %s', self.tag, self.guid)
            if LOG.isEnabledFor(logging.DEBUG):
                LOG.debug('%s <- %s', self.tag, _masked(msg))
            req_id = header.get('reqID')
            if header.get('msgtype') == 'RESPONSE' and req_id in self.pending:
                fut = self.pending.pop(req_id)
                if not fut.done():
                    fut.set_result(msg)
                continue
            resource = header.get('resource') or ''
            if header.get('method') == 'NOTIFY' and resource.startswith('/') and 200 <= int(header.get('status', 200)) < 300:
                try:
                    await self._handle(resource, msg.get('body') or {})
                except Exception:
                    LOG.exception('%s erreur de traitement de %s', self.tag, resource)

    async def request(self, method, resource, body=None, version=1, timeout=10, _retry=True):
        ws = self.ws
        if ws is None:
            raise ConnectionError('barre non connectée')
        token = await self.d.auth.token()
        self.req_id += 1
        req_id = self.req_id
        msg = {
            'header': {
                'device': self.guid,
                'method': method,
                'msgtype': 'REQUEST',
                'reqID': req_id,
                'resource': resource,
                'status': 200,
                'token': token,
                'version': version,
            },
            'body': body or {},
        }
        fut = asyncio.get_running_loop().create_future()
        self.pending[req_id] = fut
        if LOG.isEnabledFor(logging.DEBUG):
            LOG.debug('%s -> %s', self.tag, _masked(msg))
        try:
            await ws.send(json.dumps(msg))
            resp = await asyncio.wait_for(fut, timeout)
        finally:
            self.pending.pop(req_id, None)

        status = int((resp.get('header') or {}).get('status', 200))
        error = resp.get('error') or {}
        if status == 401 and _retry:
            if 'not before' in str(error.get('message', '')).lower():
                await asyncio.sleep(2)  # clock skew between the soundbar and the token issuer
            else:
                LOG.info('%s jeton refusé (%s), renouvellement', self.tag, error.get('message'))
                self.d.auth.invalidate()
            return await self.request(method, resource, body, version, timeout, _retry=False)
        if not 200 <= status < 300:
            raise BoseError(status, error.get('message', ''))
        return resp.get('body') or {}

    # ---------------------------------------------------------------- state

    async def refresh(self):
        for resource in REFRESH_RESOURCES:
            if resource in self.unsupported:
                continue
            try:
                body = await self.request('GET', resource)
                await self._handle(resource, body)
            except BoseError as e:
                if e.status in (400, 403, 404, 405, 501):
                    LOG.info('%s %s non disponible sur ce modèle (%s)', self.tag, resource, e)
                    self.unsupported.add(resource)
                else:
                    LOG.warning('%s lecture de %s : %s', self.tag, resource, e)
            except asyncio.TimeoutError:
                LOG.warning('%s lecture de %s : pas de réponse', self.tag, resource)

    async def _update(self, values):
        values = {k: v for k, v in values.items() if v is not None}
        if values:
            await self.d.jeedom.send({'type': 'update', 'eqLogic': self.eq_id, 'values': values})

    async def _select_values(self, cmd, values):
        if values and self.sent_selects.get(cmd) != values:
            self.sent_selects[cmd] = values
            await self.d.jeedom.send({'type': 'select_values', 'eqLogic': self.eq_id, 'cmd': cmd, 'values': values})

    async def _handle(self, resource, body):
        if not isinstance(body, dict):
            return
        if resource == '/system/power/control':
            power = str(body.get('power', ''))
            if power:
                await self._update({'power_state': power, 'power': 1 if power.upper() == 'ON' else 0})

        elif resource == '/audio/volume':
            values = {}
            if 'value' in body:
                values['volume'] = body['value']
            if 'muted' in body:
                values['mute'] = 1 if body['muted'] else 0
            await self._update(values)

        elif resource == '/content/nowPlaying':
            await self._update(self._now_playing(body))

        elif resource == '/audio/mode':
            await self._update({'audio_mode': body.get('value')})
            modes = (body.get('properties') or {}).get('supportedValues') or []
            await self._select_values('audio_mode_set', [{'value': str(m), 'label': str(m)} for m in modes])

        elif resource == '/audio/format':
            for key in ('value', 'format', 'audioFormat', 'name'):
                if isinstance(body.get(key), str):
                    await self._update({'audio_format': body[key]})
                    break

        elif resource == '/system/info':
            await self.d.jeedom.send({
                'type': 'device_info', 'eqLogic': self.eq_id,
                'guid': body.get('guid') or self.guid,
                'productType': body.get('productType') or body.get('productName') or '',
                'serialNumber': body.get('serialNumber') or '',
                'softwareVersion': body.get('softwareVersion') or '',
                'productName': body.get('name') or '',
            })
            await self._update({'name': body.get('name'), 'firmware': body.get('softwareVersion')})

        elif resource == '/system/productName':
            await self._update({'name': body.get('name')})

        elif resource == '/system/sources':
            await self._select_values('source_set', self._sources(body))

        elif resource in AUDIO_BY_RESOURCE:
            setting = AUDIO_BY_RESOURCE[resource]
            await self._update({setting: body.get('value')})
            props = body.get('properties') or {}
            if 'min' in props and 'max' in props:
                rng = (props['min'], props['max'])
                if self.sent_ranges.get(setting) != rng:
                    self.sent_ranges[setting] = rng
                    await self.d.jeedom.send({'type': 'range', 'eqLogic': self.eq_id, 'setting': setting,
                                              'min': rng[0], 'max': rng[1]})

    @staticmethod
    def _now_playing(body):
        metadata = body.get('metadata') or {}
        state = body.get('state') or {}
        source = body.get('source') or {}
        container = (body.get('container') or {}).get('contentItem') or {}
        track = (body.get('track') or {}).get('contentItem') or {}
        return {
            'play_status': state.get('status', ''),
            'source': source.get('sourceDisplayName') or container.get('sourceAccount') or container.get('source') or '',
            'title': metadata.get('trackName', ''),
            'artist': metadata.get('artist', ''),
            'album': metadata.get('album', ''),
            'art': track.get('containerArt') or container.get('containerArt') or '',
        }

    @staticmethod
    def _sources(body):
        result, seen = [], set()
        for s in body.get('sources') or []:
            if not isinstance(s, dict) or s.get('visible') is False:
                continue
            source = s.get('sourceName')
            if not source:
                continue
            account = s.get('sourceAccountName') or ''
            value = f'{source}~{account}'
            if value in seen:
                continue
            seen.add(value)
            result.append({'value': value, 'label': s.get('displayName') or account or source})
        return result

    # ---------------------------------------------------------------- commands

    async def command(self, cmd, value):
        if cmd == 'refresh':
            await self.refresh()
            return

        transport = {'play': 'PLAY', 'pause': 'PAUSE', 'next': 'SKIPNEXT', 'previous': 'SKIPPREVIOUS'}
        audio_set = {lid + '_set': res for lid, res in AUDIO_SETTINGS.items()}

        if cmd in ('on', 'off'):
            resource = '/system/power/control'
            await self.request('POST', resource, {'power': 'ON' if cmd == 'on' else 'OFF'})
        elif cmd == 'volume_set':
            resource = '/audio/volume'
            await self.request('PUT', resource, {'value': int(round(float(value)))})
        elif cmd in ('volume_up', 'volume_down'):
            resource = '/audio/volume'
            await self.request('PUT', '/audio/volume/' + ('increment' if cmd == 'volume_up' else 'decrement'), {})
        elif cmd in ('mute_on', 'mute_off'):
            resource = '/audio/volume'
            await self.request('PUT', resource, {'muted': cmd == 'mute_on'})
        elif cmd in transport:
            resource = '/content/nowPlaying'
            await self.request('PUT', '/content/transportControl', {'state': transport[cmd]})
        elif cmd == 'tv':
            resource = '/content/nowPlaying'
            await self.request('POST', '/content/playbackRequest', {'source': 'PRODUCT', 'sourceAccount': 'TV'})
        elif cmd == 'source_set':
            if not value:
                raise ValueError('aucune source choisie')
            source, _, account = str(value).partition('~')
            resource = '/content/nowPlaying'
            await self.request('POST', '/content/playbackRequest', {'source': source, 'sourceAccount': account})
        elif cmd == 'audio_mode_set':
            if not value:
                raise ValueError('aucun mode choisi')
            resource = '/audio/mode'
            await self.request('POST', resource, {'value': str(value)})
        elif cmd in audio_set:
            resource = '/audio/' + audio_set[cmd]
            await self.request('POST', resource, {'value': int(round(float(value)))})
        else:
            raise ValueError(f'commande inconnue : {cmd}')

        # Read back the state (notifications usually arrive too)
        try:
            await self._handle(resource, await self.request('GET', resource))
        except (BoseError, asyncio.TimeoutError):
            pass


# --------------------------------------------------------------------------- #
# Daemon                                                                      #
# --------------------------------------------------------------------------- #

class Daemon:

    def __init__(self, args):
        self.args = args
        self.poll = args.poll
        self.jeedom = Jeedom(args.callback, args.apikey)
        self.auth = Auth(args.datadir, self.jeedom)
        self.devices = {}
        self.tasks = set()
        self.stop_event = asyncio.Event()

    async def run(self):
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self.stop_event.set)

        server = await asyncio.start_server(self._client, '127.0.0.1', self.args.socketport)
        with open(self.args.pid, 'w') as f:
            f.write(str(os.getpid()))
        LOG.info('Démon démarré, écoute sur 127.0.0.1:%d', self.args.socketport)
        await self.jeedom.send({'type': 'daemon_ready'})

        await self.stop_event.wait()
        LOG.info('Arrêt du démon')
        server.close()
        for dev in list(self.devices.values()):
            await dev.stop()
        try:
            os.remove(self.args.pid)
        except OSError:
            pass

    async def _client(self, reader, writer):
        try:
            data = await asyncio.wait_for(reader.read(), 10)
            msg = json.loads(data.decode('utf-8'))
        except (asyncio.TimeoutError, ValueError, UnicodeDecodeError) as e:
            LOG.warning('Message de Jeedom illisible : %s', e)
            return
        finally:
            writer.close()
        if msg.get('apikey') != self.args.apikey:
            LOG.error('Message refusé : clé API invalide')
            return
        try:
            await self._dispatch(msg)
        except Exception:
            LOG.exception('Erreur sur le message %s', msg.get('action'))

    async def _dispatch(self, msg):
        action = msg.get('action')
        if action == 'config':
            if self.auth.configure(msg.get('email') or '', msg.get('password') or ''):
                LOG.info('Identifiants Bose mis à jour')
                for dev in list(self.devices.values()):
                    await dev.stop()
                    dev.start()

        elif action == 'devices':
            wanted = {str(d['id']): d for d in msg.get('devices') or []}
            for key in list(self.devices):
                dev = self.devices[key]
                if key not in wanted or wanted[key]['host'] != dev.host:
                    await dev.stop()
                    del self.devices[key]
            for key, d in wanted.items():
                if key not in self.devices:
                    dev = Soundbar(self, d['id'], d['host'])
                    self.devices[key] = dev
                    dev.start()
            LOG.info('%d barre(s) suivie(s)', len(self.devices))

        elif action == 'command':
            dev = self.devices.get(str(msg.get('eqLogic')))
            if dev is None:
                LOG.warning('Commande pour un équipement inconnu : %s', msg.get('eqLogic'))
                return
            LOG.info('%s commande %s %s', dev.tag, msg.get('cmd'), '' if msg.get('value') is None else msg.get('value'))
            task = asyncio.create_task(self._run_command(dev, msg.get('cmd'), msg.get('value')))
            self.tasks.add(task)  # keep a reference until it is done
            task.add_done_callback(self.tasks.discard)

        else:
            LOG.warning('Action inconnue : %s', action)

    @staticmethod
    async def _run_command(dev, cmd, value):
        try:
            await dev.command(cmd, value)
        except Exception as e:
            LOG.error('%s commande %s en échec : %s', dev.tag, cmd, e)


def main():
    parser = argparse.ArgumentParser(description='Bose Smart Soundbar daemon for Jeedom')
    parser.add_argument('--loglevel', default='info')
    parser.add_argument('--socketport', type=int, default=55121)
    parser.add_argument('--callback', required=True)
    parser.add_argument('--apikey', required=True)
    parser.add_argument('--pid', required=True)
    parser.add_argument('--datadir', required=True)
    parser.add_argument('--poll', type=int, default=300)
    args = parser.parse_args()

    levels = {'debug': logging.DEBUG, 'info': logging.INFO, 'notice': logging.INFO, 'warning': logging.WARNING,
              'error': logging.ERROR, 'critical': logging.CRITICAL, 'none': logging.CRITICAL + 10}
    logging.basicConfig(level=levels.get(args.loglevel.lower(), logging.INFO), stream=sys.stdout,
                        format='[%(asctime)s][%(levelname)s] : %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    for noisy in ('websockets', 'urllib3', 'pybose'):
        logging.getLogger(noisy).setLevel(max(logging.WARNING, LOG.getEffectiveLevel()))

    os.makedirs(args.datadir, exist_ok=True)
    asyncio.run(Daemon(args).run())


if __name__ == '__main__':
    main()
