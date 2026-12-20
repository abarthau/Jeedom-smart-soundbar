<?php
/* This file is part of the Jeedom plugin boseSoundbar.
 * Licensed under the GNU General Public License v3 or later.
 */

require_once dirname(__FILE__) . '/../../../core/php/core.inc.php';
include_file('core', 'authentification', 'php');
if (!isConnect()) {
    include_file('desktop', '404', 'php');
    die();
}
?>
<form class="form-horizontal">
  <fieldset>
    <legend><i class="fas fa-user-lock"></i> {{Compte Bose}}</legend>
    <div class="alert alert-info">
      {{La barre de son refuse toute commande locale sans jeton signé par Bose. Le démon se connecte une fois à votre compte Bose (celui de l'application Bose) pour obtenir ce jeton, puis le renouvelle automatiquement. Les commandes passent ensuite en local, directement vers la barre.}}
    </div>
    <div class="form-group">
      <label class="col-md-4 control-label">{{Adresse e-mail du compte Bose}}</label>
      <div class="col-md-4">
        <input class="configKey form-control" data-l1key="email" autocomplete="off"/>
      </div>
    </div>
    <div class="form-group">
      <label class="col-md-4 control-label">{{Mot de passe du compte Bose}}</label>
      <div class="col-md-4">
        <input type="password" class="configKey form-control" data-l1key="password" autocomplete="new-password"/>
      </div>
    </div>
    <legend><i class="fas fa-cogs"></i> {{Démon}}</legend>
    <div class="form-group">
      <label class="col-md-4 control-label">{{Port interne du démon}}
        <sup><i class="fas fa-question-circle tooltips" title="{{Port local utilisé entre Jeedom et le démon. Ne changer qu'en cas de conflit.}}"></i></sup>
      </label>
      <div class="col-md-2">
        <input class="configKey form-control" data-l1key="socketport" placeholder="55121"/>
      </div>
    </div>
    <div class="form-group">
      <label class="col-md-4 control-label">{{Rafraîchissement complet (s)}}
        <sup><i class="fas fa-question-circle tooltips" title="{{Les changements arrivent en temps réel ; ce délai sert seulement de filet de sécurité.}}"></i></sup>
      </label>
      <div class="col-md-2">
        <input class="configKey form-control" data-l1key="pollInterval" placeholder="300"/>
      </div>
    </div>
  </fieldset>
</form>
