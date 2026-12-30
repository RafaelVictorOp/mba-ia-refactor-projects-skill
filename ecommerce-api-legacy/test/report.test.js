const test = require('node:test');
const assert = require('node:assert/strict');
const { createDatabase } = require('../src/database');
const report = require('../src/models/financialReport');

test('report handles missing users, missing payments, retries, unpaid amounts and empty courses', async t => {
    const db = await createDatabase();
    t.after(() => db.close());
    await db.exec(`
        INSERT INTO courses VALUES (3, 'Empty', 1, 1);
        INSERT INTO enrollments VALUES (2, NULL, 2), (3, 1, 2);
        INSERT INTO payments VALUES (2, 1, 100, 'PAID'), (3, 3, 50, 'DENIED');
    `);
    const all = t.mock.method(db, 'all');
    const get = t.mock.method(db, 'get');
    assert.deepEqual(await report(db), [
        { course: 'Clean Architecture', revenue: 997, students: [{ student: 'Leonan', paid: 997 }] },
        { course: 'Docker', revenue: 0, students: [{ student: 'Unknown', paid: 0 }, { student: 'Leonan', paid: 50 }] },
        { course: 'Empty', revenue: 0, students: [] }
    ]);
    assert.equal(all.mock.callCount() + get.mock.callCount(), 1);
    await db.exec('DELETE FROM payments; DELETE FROM enrollments; DELETE FROM courses;');
    assert.deepEqual(await report(db), []);
});
