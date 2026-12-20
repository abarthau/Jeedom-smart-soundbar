<?php
/* This file is part of the Jeedom plugin boseSoundbar.
 * Licensed under the GNU General Public License v3 or later.
 */

require_once __DIR__ . '/../../../../core/php/core.inc.php';

class boseSoundbar extends eqLogic {

    /** Plugin config keys stored encrypted in the Jeedom database */
    public static $_encryptConfigKey = array('password', 'tokens');

    /** Audio settings exposed as sliders: logicalId => label */
    const AUDIO_SETTINGS = array(
        'bass' => 'Graves',
        'treble' => 'Aigus',
        'center' => 'Canal central',
        'subwoofer' => 'Caisson de basses',
        'surround' => 'Surround',
        'height' => 'Hauteur',
    );

    /* ------------------------------------------------------------------ */
    /* Paths                                                              */
    /* ------------------------------------------------------------------ */

    private static function resourcesPath() {
        return realpath(__DIR__ . '/../../resources');
    }

    private static function venvPython() {
        return self::resourcesPath() . '/venv/bin/python3';
    }

    /* ------------------------------------------------------------------ */
    /* Dependencies                                                       */
    /* ------------------------------------------------------------------ */

    public static function dependancy_info() {
        $return = array();
        $return['log'] = log::getPathToLog(__CLASS__ . '_update');
        $return['progress_file'] = jeedom::getTmpFolder(__CLASS__) . '/dependance';
        $return['state'] = 'nok';
        if (file_exists($return['progress_file'])) {
            $return['state'] = 'in_progress';
        } elseif (file_exists(self::venvPython())) {
            $out = array();
            $rc = 1;
            exec(escapeshellarg(self::venvPython()) . ' -c "import pybose, websockets, requests, jwt" 2>&1', $out, $rc);
            if ($rc === 0) {
                $return['state'] = 'ok';
            }
        }
        return $return;
    }

    public static function dependancy_install() {
        log::remove(__CLASS__ . '_update');
        return array(
            'script' => self::resourcesPath() . '/install_apt.sh ' . jeedom::getTmpFolder(__CLASS__) . '/dependance',
            'log' => log::getPathToLog(__CLASS__ . '_update'),
        );
    }

    /* ------------------------------------------------------------------ */
    /* Daemon                                                             */
    /* ------------------------------------------------------------------ */

    public static function deamon_info() {
        $return = array();
        $return['log'] = __CLASS__ . 'd';
        $return['state'] = 'nok';
        $pidFile = jeedom::getTmpFolder(__CLASS__) . '/deamon.pid';
        if (file_exists($pidFile)) {
            if (@posix_getsid(trim(file_get_contents($pidFile)))) {
                $return['state'] = 'ok';
            } else {
                shell_exec(system::getCmdSudo() . 'rm -rf ' . $pidFile . ' 2>&1 > /dev/null');
            }
        }
        $return['launchable'] = 'ok';
        if (trim(config::byKey('email', __CLASS__)) == '' || config::byKey('password', __CLASS__) == '') {
            $return['launchable'] = 'nok';
            $return['launchable_message'] = __('Renseignez l\'e-mail et le mot de passe du compte Bose', __FILE__);
        }
        return $return;
    }

    public static function deamon_start() {
        self::deamon_stop();
        $deamon_info = self::deamon_info();
        if ($deamon_info['launchable'] != 'ok') {
            throw new Exception(__('Veuillez vérifier la configuration', __FILE__));
        }

        $callback = network::getNetworkAccess('internal', 'http:127.0.0.1:port:comp') . '/plugins/boseSoundbar/core/php/jeeBoseSoundbar.php';
        $cmd = escapeshellarg(self::venvPython()) . ' ' . escapeshellarg(self::resourcesPath() . '/boseSoundbard/boseSoundbard.py');
        $cmd .= ' --loglevel ' . log::convertLogLevel(log::getLogLevel(__CLASS__));
        $cmd .= ' --socketport ' . intval(config::byKey('socketport', __CLASS__, 55121));
        $cmd .= ' --callback ' . escapeshellarg($callback);
        $cmd .= ' --apikey ' . escapeshellarg(jeedom::getApiKey(__CLASS__));
        $cmd .= ' --pid ' . escapeshellarg(jeedom::getTmpFolder(__CLASS__) . '/deamon.pid');
        $cmd .= ' --poll ' . max(30, intval(config::byKey('pollInterval', __CLASS__, 300)));
        log::add(__CLASS__, 'info', 'Lancement du démon');
        exec($cmd . ' >> ' . log::getPathToLog(__CLASS__ . 'd') . ' 2>&1 &');

        $i = 0;
        while ($i < 20) {
            $deamon_info = self::deamon_info();
            if ($deamon_info['state'] == 'ok') {
                break;
            }
            sleep(1);
            $i++;
        }
        if ($i >= 20) {
            log::add(__CLASS__, 'error', __('Impossible de lancer le démon, vérifiez le log', __FILE__), 'unableStartDeamon');
            return false;
        }
        message::removeAll(__CLASS__, 'unableStartDeamon');
        // The daemon calls back with "daemon_ready" once its socket listens; syncDaemon() then pushes config.
        return true;
    }

    public static function deamon_stop() {
        $pidFile = jeedom::getTmpFolder(__CLASS__) . '/deamon.pid';
        if (file_exists($pidFile)) {
            $pid = intval(trim(file_get_contents($pidFile)));
            system::kill($pid);
        }
        system::kill('boseSoundbard.py');
        sleep(1);
    }

    public static function sendToDaemon($params) {
        $deamon_info = self::deamon_info();
        if ($deamon_info['state'] != 'ok') {
            throw new Exception(__('Le démon n\'est pas démarré', __FILE__));
        }
        $params['apikey'] = jeedom::getApiKey(__CLASS__);
        $payload = json_encode($params);
        $socket = socket_create(AF_INET, SOCK_STREAM, 0);
        if (!@socket_connect($socket, '127.0.0.1', intval(config::byKey('socketport', __CLASS__, 55121)))) {
            socket_close($socket);
            throw new Exception(__('Impossible de joindre le démon', __FILE__));
        }
        socket_write($socket, $payload, strlen($payload));
        socket_close($socket);
    }

    /** Push credentials and the list of enabled soundbars to the daemon. */
    public static function syncDaemon() {
        $tokens = config::byKey('tokens', __CLASS__, '');
        if (is_string($tokens)) {
            $tokens = json_decode($tokens, true);
        }
        self::sendToDaemon(array(
            'action' => 'config',
            'email' => trim(config::byKey('email', __CLASS__)),
            'password' => config::byKey('password', __CLASS__),
            'tokens' => is_array($tokens) ? $tokens : null,
        ));
        $devices = array();
        foreach (eqLogic::byType(__CLASS__, true) as $eqLogic) {
            $host = trim($eqLogic->getConfiguration('host'));
            if ($host != '') {
                $devices[] = array('id' => $eqLogic->getId(), 'host' => $host);
            }
        }
        self::sendToDaemon(array('action' => 'devices', 'devices' => $devices));
    }

    private static function syncDaemonIfRunning() {
        $deamon_info = self::deamon_info();
        if ($deamon_info['state'] == 'ok') {
            try {
                self::syncDaemon();
            } catch (Exception $e) {
                log::add(__CLASS__, 'warning', $e->getMessage());
            }
        }
    }

    /* ------------------------------------------------------------------ */
    /* Messages from the daemon                                           */
    /* ------------------------------------------------------------------ */

    public static function handleDaemonMessage($message) {
        $type = isset($message['type']) ? $message['type'] : '';
        if ($type == 'daemon_ready') {
            self::syncDaemon();
            return;
        }
        if ($type == 'auth_error') {
            log::add(__CLASS__, 'error', __('Connexion au compte Bose impossible : ', __FILE__) . $message['message'], 'authError');
            return;
        }
        if ($type == 'tokens') {
            // Bose tokens are kept in the encrypted plugin configuration, never in a web-served file
            config::save('tokens', json_encode($message['tokens']), __CLASS__);
            return;
        }
        if ($type == 'auth_ok') {
            message::removeAll(__CLASS__, 'authError');
            return;
        }

        $eqLogic = isset($message['eqLogic']) ? eqLogic::byId($message['eqLogic']) : null;
        if (!is_object($eqLogic) || $eqLogic->getEqType_name() != __CLASS__) {
            return;
        }

        switch ($type) {
            case 'update':
                foreach ($message['values'] as $logicalId => $value) {
                    $eqLogic->checkAndUpdateCmd($logicalId, $value);
                }
                break;
            case 'device_info':
                $changed = false;
                foreach (array('guid', 'productType', 'serialNumber', 'softwareVersion', 'productName') as $key) {
                    if (isset($message[$key]) && $message[$key] !== '' && $eqLogic->getConfiguration($key) != $message[$key]) {
                        $eqLogic->setConfiguration($key, $message[$key]);
                        $changed = true;
                    }
                }
                if ($changed) {
                    $eqLogic->save(true);
                }
                break;
            case 'select_values':
                // values: [{"value": "...", "label": "..."}]
                $cmd = $eqLogic->getCmd('action', $message['cmd']);
                if (is_object($cmd)) {
                    $list = array();
                    foreach ($message['values'] as $entry) {
                        $value = str_replace(array('|', ';'), ' ', $entry['value']);
                        $label = str_replace(array('|', ';'), ' ', $entry['label']);
                        $list[] = $value . '|' . $label;
                    }
                    $listValue = implode(';', $list);
                    if ($cmd->getConfiguration('listValue') != $listValue) {
                        $cmd->setConfiguration('listValue', $listValue);
                        $cmd->save();
                        $eqLogic->refreshWidget(); // the remote widget lists these values
                    }
                }
                break;
            case 'range':
                // Adjust slider bounds to what the soundbar reports
                foreach (array('info' => $message['setting'], 'action' => $message['setting'] . '_set') as $cmdType => $logicalId) {
                    $cmd = $eqLogic->getCmd($cmdType, $logicalId);
                    if (!is_object($cmd)) {
                        continue;
                    }
                    if ($cmd->getConfiguration('minValue') != $message['min'] || $cmd->getConfiguration('maxValue') != $message['max']) {
                        $cmd->setConfiguration('minValue', $message['min']);
                        $cmd->setConfiguration('maxValue', $message['max']);
                        $cmd->save();
                    }
                }
                break;
        }
    }

    /* ------------------------------------------------------------------ */
    /* Equipment lifecycle                                                */
    /* ------------------------------------------------------------------ */

    public function preSave() {
        $host = trim($this->getConfiguration('host'));
        if ($host != '' && !filter_var($host, FILTER_VALIDATE_IP) && !preg_match('/^[a-zA-Z0-9.-]+$/', $host)) {
            throw new Exception(__('Adresse IP ou nom d\'hôte invalide', __FILE__));
        }
        $this->setConfiguration('host', $host);
        if ($this->getConfiguration('remoteWidget', '') === '') {
            $this->setConfiguration('remoteWidget', 1);
        }
        if ($this->getConfiguration('remoteWidget') == 1 && $this->getDisplay('width', '') == '') {
            $this->setDisplay('width', '292px');
            $this->setDisplay('height', '300px');
        }
    }

    /* ------------------------------------------------------------------ */
    /* Remote control widget                                              */
    /* ------------------------------------------------------------------ */

    /** <option> list from a select command's listValue ("value|label;value|label") */
    private function selectOptions($logicalId) {
        $cmd = $this->getCmd('action', $logicalId);
        if (!is_object($cmd) || trim($cmd->getConfiguration('listValue')) == '') {
            return '';
        }
        $html = '';
        foreach (explode(';', $cmd->getConfiguration('listValue')) as $entry) {
            $parts = explode('|', $entry, 2);
            $value = $parts[0];
            $label = isset($parts[1]) ? $parts[1] : $parts[0];
            $html .= '<option value="' . htmlspecialchars($value, ENT_QUOTES) . '">' . htmlspecialchars($label, ENT_QUOTES) . '</option>';
        }
        return $html;
    }

    public function toHtml($_version = 'dashboard') {
        if ($this->getConfiguration('remoteWidget', 1) != 1) {
            return parent::toHtml($_version);
        }
        $replace = $this->preToHtml($_version);
        if (!is_array($replace)) {
            return $replace;
        }
        $version = jeedom::versionAlias($_version);
        foreach ($this->getCmd() as $cmd) {
            $logicalId = $cmd->getLogicalId();
            $replace['#' . $logicalId . '_id#'] = $cmd->getId();
            if ($cmd->getType() == 'info') {
                // Metadata comes from the soundbar (track titles…): always escape it
                $replace['#' . $logicalId . '#'] = htmlspecialchars((string) $cmd->execCmd(), ENT_QUOTES);
            }
        }
        $replace['#source_options#'] = $this->selectOptions('source_set');
        $replace['#mode_options#'] = $this->selectOptions('audio_mode_set');
        $replace['#remote_version#'] = 'bose-' . $version;
        return $this->postToHtml($_version, template_replace($replace, getTemplate('core', 'dashboard', 'boseSoundbar', __CLASS__)));
    }

    public function postSave() {
        $this->createCommands();
        self::syncDaemonIfRunning();
    }

    public function postRemove() {
        self::syncDaemonIfRunning();
    }

    private function commandDefinitions() {
        $defs = array(
            // Information
            array('connected', 'Connectée', 'info', 'binary'),
            array('power', 'Alimentation', 'info', 'binary', array('generic' => 'MEDIA_STATE')),
            array('power_state', 'État alimentation', 'info', 'string'),
            array('volume', 'Volume', 'info', 'numeric', array('generic' => 'MEDIA_VOLUME', 'unite' => '%', 'min' => 0, 'max' => 100)),
            array('mute', 'Sourdine', 'info', 'binary'),
            array('play_status', 'Statut lecture', 'info', 'string', array('generic' => 'MEDIA_STATUS')),
            array('source', 'Source', 'info', 'string'),
            array('title', 'Titre', 'info', 'string', array('generic' => 'MEDIA_TITLE')),
            array('artist', 'Artiste', 'info', 'string', array('generic' => 'MEDIA_ARTIST')),
            array('album', 'Album', 'info', 'string', array('generic' => 'MEDIA_ALBUM')),
            array('art', 'Pochette', 'info', 'string', array('visible' => 0)),
            array('audio_mode', 'Mode audio', 'info', 'string'),
            array('audio_format', 'Format audio', 'info', 'string'),
            array('name', 'Nom', 'info', 'string', array('visible' => 0)),
            array('firmware', 'Firmware', 'info', 'string', array('visible' => 0)),
        );
        foreach (self::AUDIO_SETTINGS as $id => $label) {
            $defs[] = array($id, $label, 'info', 'numeric', array('visible' => 0));
        }
        $defs = array_merge($defs, array(
            // Actions
            array('on', 'Allumer', 'action', 'other', array('generic' => 'MEDIA_ON', 'value' => 'power')),
            array('off', 'Éteindre', 'action', 'other', array('generic' => 'MEDIA_OFF', 'value' => 'power')),
            array('volume_set', 'Régler le volume', 'action', 'slider', array('generic' => 'SET_VOLUME', 'value' => 'volume', 'min' => 0, 'max' => 100)),
            array('volume_up', 'Volume +', 'action', 'other'),
            array('volume_down', 'Volume -', 'action', 'other'),
            array('mute_on', 'Sourdine on', 'action', 'other', array('generic' => 'MEDIA_MUTE', 'value' => 'mute')),
            array('mute_off', 'Sourdine off', 'action', 'other', array('generic' => 'MEDIA_UNMUTE', 'value' => 'mute')),
            array('play', 'Lecture', 'action', 'other', array('generic' => 'MEDIA_RESUME')),
            array('pause', 'Pause', 'action', 'other', array('generic' => 'MEDIA_PAUSE')),
            array('next', 'Suivant', 'action', 'other', array('generic' => 'MEDIA_NEXT')),
            array('previous', 'Précédent', 'action', 'other', array('generic' => 'MEDIA_PREVIOUS')),
            array('tv', 'Source TV', 'action', 'other'),
            array('source_set', 'Choisir la source', 'action', 'select'),
            array('audio_mode_set', 'Choisir le mode audio', 'action', 'select', array('value' => 'audio_mode')),
        ));
        foreach (self::AUDIO_SETTINGS as $id => $label) {
            $defs[] = array($id . '_set', 'Régler ' . lcfirst($label), 'action', 'slider', array('value' => $id, 'visible' => 0));
        }
        $defs[] = array('refresh', 'Rafraîchir', 'action', 'other');
        return $defs;
    }

    public function createCommands() {
        $order = 0;
        foreach ($this->commandDefinitions() as $def) {
            list($logicalId, $name, $type, $subType) = $def;
            $opt = isset($def[4]) ? $def[4] : array();
            $cmd = $this->getCmd($type, $logicalId);
            if (is_object($cmd)) {
                $order++;
                continue;
            }
            $cmd = new boseSoundbarCmd();
            $cmd->setEqLogic_id($this->getId());
            $cmd->setLogicalId($logicalId);
            $cmd->setName(__($name, __FILE__));
            $cmd->setType($type);
            $cmd->setSubType($subType);
            $cmd->setOrder($order++);
            $cmd->setIsVisible(isset($opt['visible']) ? $opt['visible'] : 1);
            if ($type == 'info') {
                $cmd->setIsHistorized(0);
            }
            if (isset($opt['generic'])) {
                $cmd->setGeneric_type($opt['generic']);
            }
            if (isset($opt['unite'])) {
                $cmd->setUnite($opt['unite']);
            }
            if (isset($opt['min'])) {
                $cmd->setConfiguration('minValue', $opt['min']);
                $cmd->setConfiguration('maxValue', $opt['max']);
            }
            if (isset($opt['value'])) {
                $info = $this->getCmd('info', $opt['value']);
                if (is_object($info)) {
                    $cmd->setValue($info->getId());
                }
            }
            $cmd->save();
        }
    }
}

class boseSoundbarCmd extends cmd {

    public function dontRemoveCmd() {
        return true;
    }

    public function execute($_options = array()) {
        if ($this->getType() != 'action') {
            return;
        }
        $eqLogic = $this->getEqLogic();
        $value = null;
        switch ($this->getSubType()) {
            case 'slider':
                $value = isset($_options['slider']) ? $_options['slider'] : null;
                break;
            case 'select':
                $value = isset($_options['select']) ? $_options['select'] : null;
                break;
        }
        boseSoundbar::sendToDaemon(array(
            'action' => 'command',
            'eqLogic' => $eqLogic->getId(),
            'cmd' => $this->getLogicalId(),
            'value' => $value,
        ));
    }
}
