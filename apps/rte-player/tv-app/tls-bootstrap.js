/* jshint ignore:start */
// Boot the NaCl TLS transport for RTÉ media hosts only (vod.rte.ie/live.rte.ie).
// Must run before fetch.js so whatwg-fetch binds to the patched XHR.
(function (root) {
    try {
        if (!root.LegacyTLS || !root.LegacyLogger || !root.LegacyCDNJournal) return;
        var log = root.LegacyLogger.create(80);
        var storage = (function () { try { return root.localStorage || {}; } catch (e) { return {}; } }());
        var container = root.document && root.document.getElementById('tls-module');
        if (!container && root.document) {
            container = root.document.createElement('div');
            container.id = 'tls-module';
            container.style.position = 'absolute';
            container.style.left = '-10px';
            container.style.top = '-10px';
            container.style.width = '1px';
            container.style.height = '1px';
            container.style.overflow = 'hidden';
            (root.document.body || root.document.documentElement || root.document).appendChild(container);
        }
        if (!container) return;
        // NaCl plugin may not initialise when hidden via display:none.
        container.style.display = '';
        if (!container.style.width) container.style.width = '1px';
        if (!container.style.height) container.style.height = '1px';
        var transport = root.__rteTlsTransport;
        if (!transport || !transport.summary) {
            transport = root.LegacyTLS.create(container, log, function () {}, storage, storage, {
                mode: 'auto',
                proxyMode: 'on'
            });
        }
        root.__rteTlsTransport = transport;
        root.__rteTlsLog = log;
        if (!root.__rteTLSInstalled) {
            if (typeof transport.install === 'function') transport.install(root);
            else root.LegacyTLS.install(root, transport);
            root.__rteTLSInstalled = true;
        }
    } catch (e) {
        try { root.console && root.console.error && root.console.error('[rte-tls-bootstrap]', e && e.message || e); } catch (ignore) {}
    }
}(window));

/* jshint ignore:end */
