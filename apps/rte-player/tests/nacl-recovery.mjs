import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const code = fs.readFileSync(new URL('../src/tls-transport.js', import.meta.url), 'utf8');

function makeAnchor() {
    const anchor = {};
    Object.defineProperty(anchor, 'href', {
        get() { return this._href || ''; },
        set(value) {
            this._href = String(value);
            const match = /^([a-z][a-z0-9+.-]*):\/\/([^/:?#]+)(?::(\d+))?([^?#]*)([^#]*)/i.exec(this._href);
            if (!match) {
                this.protocol = this.host = this.hostname = this.port = this.pathname = this.search = '';
                return;
            }
            this.protocol = match[1].toLowerCase() + ':';
            this.hostname = match[2].toLowerCase();
            this.port = match[3] || '';
            this.host = this.hostname + (this.port ? ':' + this.port : '');
            this.pathname = match[4] || '/';
            this.search = match[5] || '';
        }
    });
    return anchor;
}

function harness() {
    const listeners = {};
    const children = [];
    const posted = [];
    const records = [];
    const storage = {};
    let nextModuleId = 1;

    const container = {
        addEventListener(type, callback) { (listeners[type] ||= []).push(callback); },
        removeEventListener(type, callback) {
            const list = listeners[type] || [];
            const index = list.indexOf(callback);
            if (index >= 0) list.splice(index, 1);
        },
        appendChild(node) { node.id = nextModuleId++; children.push(node); return node; },
        removeChild(node) {
            const index = children.indexOf(node);
            if (index >= 0) children.splice(index, 1);
        }
    };
    function makeModule() {
        return {
            id: 0,
            type: '',
            src: '',
            width: 0,
            height: 0,
            postMessage(message) { posted.push({ module: this.id, message }); }
        };
    }
    const document = {
        createElement(tag) {
            if (tag === 'a') return makeAnchor();
            if (tag === 'embed') return makeModule();
            throw new Error('Unexpected element ' + tag);
        }
    };
    const context = {
        document,
        localStorage: {
            getItem(key) { return Object.prototype.hasOwnProperty.call(storage, key) ? storage[key] : null; },
            setItem(key, value) { storage[key] = String(value); }
        },
        navigator: { userAgent: 'nacl-recovery-test' },
        ArrayBuffer,
        Uint8Array,
        Date,
        setTimeout,
        clearTimeout,
        console
    };
    context.window = context;
    vm.createContext(context);
    vm.runInContext(code, context);

    const log = {
        record(code, detail) { records.push({ code, detail: String(detail) }); },
        read() { return records.slice(); }
    };
    const api = context.LegacyTLS.create(container, log, () => {});
    const current = () => children[children.length - 1];
    function emit(type, data, target) {
        (listeners[type] || []).slice().forEach(callback => callback({ type, target: target || current(), data }));
    }
    return {
        api,
        records,
        current,
        ready(target) { emit('message', { type: 'ready', ok: true }, target); },
        crash() { const target = current(); emit('crash', { type: 'crash' }, target); },
        data(id, bytes) { emit('message', { type: 'data', id, body: new ArrayBuffer(bytes) }); },
        requests(moduleId, id) {
            return posted.filter(entry => entry.module === moduleId && entry.message.type === 'request' &&
                (id === undefined || entry.message.id === id));
        }
    };
}

const tick = () => new Promise(resolve => setTimeout(resolve, 0));
const h = harness();
assert.equal(h.api.summary().ready, false);
h.ready();
assert.equal(h.api.summary().ready, true);

const noBodyErrors = [];
const noBody = h.api.request('GET', 'https://vod.rte.ie/dash/manifest.mpd', {}, undefined, message => {
    if (message.type === 'error') noBodyErrors.push(message.error);
});
const initialModuleId = h.current().id;
assert.equal(h.requests(initialModuleId, noBody.id).length, 1);

h.crash();
let summary = h.api.summary();
assert.equal(summary.restarts, 1);
assert.equal(summary.recovering, true);
assert.equal(summary.failed, false);
assert.notEqual(h.current().id, initialModuleId);
assert.equal(noBodyErrors.length, 0);
h.ready();
assert.equal(h.requests(h.current().id, noBody.id).length, 1);
assert.equal(noBodyErrors.length, 0);

const partialErrors = [];
const partial = h.api.request('GET', 'https://vod.rte.ie/dash/segment.m4s', {}, undefined, message => {
    if (message.type === 'error') partialErrors.push(message.error);
});
h.data(partial.id, 4);
h.crash();
await tick();
assert.deepEqual(partialErrors, ['NaCl transport unavailable']);
assert.equal(noBodyErrors.length, 0);
h.ready();
assert.equal(h.requests(h.current().id, partial.id).length, 0);

while (h.api.summary().restarts < 12) {
    h.crash();
    h.ready();
}
assert.equal(h.api.summary().restarts, 12);
assert.equal(h.api.summary().failed, false);
h.crash();
await tick();
summary = h.api.summary();
assert.equal(summary.failed, true);
assert.equal(summary.ready, false);
assert.equal(summary.recovering, false);
assert.equal(summary.restarts, 12);
assert.ok(noBodyErrors.length > 0);
assert.equal(h.records.filter(entry => entry.code === 'tls.module-error').length, 1);
assert.equal(h.records.filter(entry => entry.code === 'tls.module-restart').length, 12);

const logText = JSON.stringify(h.records);
for (const forbidden of ['vod.rte.ie', 'manifest.mpd', 'segment.m4s', 'Bearer', 'token=', 'secret-token']) {
    assert.equal(logText.includes(forbidden), false, 'diagnostics must not contain ' + forbidden);
}

console.log('nacl-recovery: crash requeue, partial-body failure, restart cap and redaction passed');
