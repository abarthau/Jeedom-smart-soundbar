<?php
/* This file is part of the Jeedom plugin boseSoundbar.
 * Licensed under the GNU General Public License v3 or later.
 *
 * Callback endpoint for the boseSoundbard daemon.
 */

try {
    require_once dirname(__FILE__) . '/../../../../core/php/core.inc.php';

    if (!jeedom::apiAccess(init('apikey'), 'boseSoundbar')) {
        echo __('Vous n\'êtes pas autorisé à effectuer cette action', __FILE__);
        die();
    }
    if (init('test') != '') {
        echo 'OK';
        die();
    }

    $message = json_decode(file_get_contents('php://input'), true);
    if (!is_array($message)) {
        die();
    }
    $logged = $message;
    if (isset($logged['tokens'])) {
        $logged['tokens'] = '***';
    }
    log::add('boseSoundbar', 'debug', 'Message du démon : ' . json_encode($logged));
    boseSoundbar::handleDaemonMessage($message);
    echo 'OK';
} catch (Exception $e) {
    log::add('boseSoundbar', 'error', displayException($e));
}
