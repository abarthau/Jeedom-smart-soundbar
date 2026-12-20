<?php
/* This file is part of the Jeedom plugin boseSoundbar.
 * Licensed under the GNU General Public License v3 or later.
 */

require_once dirname(__FILE__) . '/../../../core/php/core.inc.php';

function boseSoundbar_install() {
    if (config::byKey('socketport', 'boseSoundbar', '') == '') {
        config::save('socketport', 55121, 'boseSoundbar');
    }
    if (config::byKey('pollInterval', 'boseSoundbar', '') == '') {
        config::save('pollInterval', 300, 'boseSoundbar');
    }
}

function boseSoundbar_update() {
    boseSoundbar_install();
    // Early versions stored the Bose tokens in data/tokens.json (inside the web root): remove it
    $oldData = __DIR__ . '/../data';
    if (file_exists($oldData . '/tokens.json')) {
        @unlink($oldData . '/tokens.json');
    }
    if (is_dir($oldData)) {
        @rmdir($oldData);
    }
    // Re-create any missing command on existing equipment
    foreach (eqLogic::byType('boseSoundbar') as $eqLogic) {
        $eqLogic->createCommands();
    }
}

function boseSoundbar_remove() {
    config::remove('tokens', 'boseSoundbar');
}
