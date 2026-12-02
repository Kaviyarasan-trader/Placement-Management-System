/* Demo mode — read-only UX helper.
 * The backend (DemoReadOnlyMiddleware) rejects every write regardless;
 * this script only hides/disables mutation controls so the demo looks clean.
 */
(function () {
    'use strict';
    if (!document.body.classList.contains('demo-readonly')) return;

    var ACTION_HREF = /\/(add|create|new|edit|delete|remove|upload|import|approve|reject|deactivate|activate|send|submit|register|reset|bulk|generate|password|profile\/edit)\b/i;
    var ACTION_TEXT = /\b(add|create|new|edit|delete|remove|upload|import|approve|reject|deactivate|activate|send|submit|register|reset|bulk\s?\w*|generate)\b/i;
    // POST endpoints a demo user may still submit (logout, own notification state).
    var ALLOWED_FORM = /logout|mark-read|mark-all-read|unread/i;

    function matchesAction(el) {
        var href = el.getAttribute('href') || '';
        var label = (el.getAttribute('title') || '') + ' ' + (el.getAttribute('aria-label') || '');
        var text = (el.textContent || '').trim();
        return ACTION_HREF.test(href) || ACTION_TEXT.test(label) || ACTION_TEXT.test(text);
    }

    function hide(el) {
        el.classList.add('demo-hidden-action');
        el.setAttribute('aria-hidden', 'true');
        el.setAttribute('tabindex', '-1');
    }

    // 1. Hide action links/buttons by href or visible label.
    document.querySelectorAll('a.btn, button.btn, .btn-group .btn, .page-actions .btn, .card-header .btn').forEach(function (el) {
        if (matchesAction(el)) hide(el);
    });

    // 2. Neutralise every POST form except whitelisted ones.
    document.querySelectorAll('form[method="post" i], form[method="POST"]').forEach(function (form) {
        var action = (form.getAttribute('action') || '') + ' ' + (form.id || '');
        if (ALLOWED_FORM.test(action)) return;
        form.querySelectorAll('button[type="submit"], input[type="submit"], button:not([type])').forEach(function (btn) {
            btn.disabled = true;
            btn.classList.add('demo-hidden-action');
            btn.setAttribute('title', 'Disabled in demo mode (read-only)');
        });
    });

    // 3. Block file inputs entirely.
    document.querySelectorAll('input[type="file"]').forEach(function (inp) {
        inp.disabled = true;
    });
})();
