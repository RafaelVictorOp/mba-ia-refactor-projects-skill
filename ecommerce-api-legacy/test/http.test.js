const test = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { randomBytes } = require('node:crypto');
const { createApp } = require('../src/app');
const { createDatabase } = require('../src/database');
const loadConfig = require('../src/config');

const token = randomBytes(32).toString('hex');
const purchase = { usr: 'Ana', eml: 'a@example.test', c_id: 1, card: '4-test' };

async function setup(t, adminToken) {
    const db = await createDatabase();
    const server = createApp(db, { adminToken }).listen(0, '127.0.0.1');
    t.after(async () => {
        await new Promise(resolve => server.close(resolve));
        await db.close();
    });
    await once(server, 'listening');
    async function request(method, path, body) {
        return fetch(`http://127.0.0.1:${server.address().port}/api/${path}`, {
            method,
            headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
            body: typeof body === 'string' ? body : JSON.stringify(body),
            signal: AbortSignal.timeout(3000)
        });
    }
    return { db, request };
}

test('missing token disables administrative actions and leaves checkout available', async t => {
    assert.throws(() => loadConfig({ ADMIN_TOKEN: 'short' }), /ADMIN_TOKEN/);
    assert.throws(() => loadConfig({ PORT: 'invalid' }), /PORT/);
    const { request } = await setup(t);
    assert.equal((await request('GET', 'admin/financial-report')).status, 503);
    assert.equal((await request('DELETE', 'users/1')).status, 503);
    assert.equal((await request('POST', 'checkout', purchase)).status, 200);
});

test('malformed input returns 400 before any database write', async t => {
    const { request, db } = await setup(t, token);
    for (const patch of [{ usr: ' ' }, { eml: 'invalid' }, { pwd: {} }, { c_id: -1 },
        { c_id: true }, { c_id: 1.5 }, { card: 4 }, { card: [] }]) {
        assert.equal((await request('POST', 'checkout', { ...purchase, ...patch })).status, 400);
    }
    assert.equal((await request('POST', 'checkout', '{')).status, 400);
    assert.equal((await request('DELETE', 'users/nope')).status, 400);
    assert.equal((await db.get('SELECT count(*) AS n FROM users')).n, 1);
});

test('database failures return 500 without exposing input or SQL and allow recovery', async t => {
    const { request, db } = await setup(t, token);
    const logs = t.mock.method(console, 'error', () => {});
    await db.exec("CREATE TRIGGER block BEFORE DELETE ON users BEGIN SELECT RAISE(ABORT, 'fixture'); END;");
    assert.equal((await request('DELETE', 'users/1')).status, 500);
    await db.exec('ALTER TABLE courses RENAME TO unavailable');
    for (const response of [await request('GET', 'admin/financial-report'),
        await request('POST', 'checkout', purchase)]) {
        assert.equal(response.status, 500);
        assert.equal(await response.text(), 'Erro DB');
    }
    assert.equal(logs.mock.callCount(), 3);
    const data = JSON.stringify(logs.mock.calls.map(call => call.arguments));
    for (const value of [token, purchase.card, purchase.eml, 'fixture', 'SELECT']) assert.ok(!data.includes(value));
    await db.exec('ALTER TABLE unavailable RENAME TO courses');
    assert.equal((await request('GET', 'admin/financial-report')).status, 200);
});
