const test = require('node:test');
const assert = require('node:assert/strict');
const { createDatabase } = require('../src/database');
const checkout = require('../src/services/checkout');
const users = require('../src/models/users');

const purchase = { name: 'Ana', email: 'a@example.test', courseId: 2, card: '4-test' };

async function setup(t) {
    const db = await createDatabase();
    t.after(() => db.close());
    return db;
}

for (const table of ['enrollments', 'payments', 'audit_logs']) {
    test('rollback on failed insert into ' + table, async t => {
        const db = await setup(t);
        await db.exec(`CREATE TRIGGER fail BEFORE INSERT ON ${table}
            BEGIN SELECT RAISE(ABORT, 'fixture'); END;`);
        await assert.rejects(checkout(db, purchase), /fixture/);
        assert.deepEqual(await db.get(`SELECT
            (SELECT count(*) FROM enrollments) AS enrollments,
            (SELECT count(*) FROM payments) AS payments,
            (SELECT count(*) FROM audit_logs) AS audits`), { enrollments: 1, payments: 1, audits: 0 });
        await db.exec('DROP TRIGGER fail');
        assert.equal(await checkout(db, purchase), 2);
    });
}

test('concurrent purchases reuse one user and reference the correct enrollment', async t => {
    const db = await setup(t);
    await db.run("INSERT INTO payments VALUES (10, 1, 0, 'DENIED')");
    const ids = await Promise.all([checkout(db, purchase), checkout(db, { ...purchase, courseId: 1 })]);
    assert.deepEqual(ids, [2, 3]);
    assert.deepEqual(await db.all('SELECT user_id FROM enrollments WHERE id > 1'), [{ user_id: 2 }, { user_id: 2 }]);
    assert.deepEqual(await db.all('SELECT enrollment_id, amount FROM payments WHERE id > 10 ORDER BY id'),
        [{ enrollment_id: 2, amount: 497 }, { enrollment_id: 3, amount: 997 }]);
    assert.equal((await db.get('SELECT COUNT(*) AS n FROM audit_logs')).n, 2);
});

test('refusal keeps the user without a default password or a new enrollment', async t => {
    const db = await setup(t);
    await assert.rejects(checkout(db, { ...purchase, card: '5-test' }), { code: 'DENIED' });
    assert.deepEqual(await db.get('SELECT pass FROM users WHERE id = 2'), { pass: null });
    assert.equal(await db.get('SELECT * FROM enrollments WHERE id = 2'), undefined);
});

test('same password produces distinct salted hashes, without logging purchase data', async t => {
    const db = await setup(t);
    const logs = t.mock.method(console, 'log', () => {});
    const password = 'synthetic-password';
    await checkout(db, { ...purchase, password });
    await checkout(db, { ...purchase, email: 'b@example.test', password });
    const rows = await db.all('SELECT pass FROM users WHERE pass IS NOT NULL');
    assert.equal(rows.length, 2);
    assert.notEqual(rows[0].pass, rows[1].pass);
    for (const { pass } of rows) {
        assert.match(pass, /^scrypt\$32768\$8\$3\$/);
        assert.ok(!pass.includes(password));
    }
    assert.equal(logs.mock.callCount(), 0);
});

test('deletion clears the reference and keeps enrollment and payment', async t => {
    const db = await setup(t);
    await users.remove(db, 1);
    assert.deepEqual(await db.get('SELECT user_id FROM enrollments'), { user_id: null });
    assert.deepEqual(await db.get('SELECT amount FROM payments'), { amount: 997 });
    assert.deepEqual(await db.all('PRAGMA foreign_key_check'), []);
    await assert.rejects(db.run('INSERT INTO enrollments (user_id, course_id) VALUES (999, 1)'), /FOREIGN KEY/);
});
