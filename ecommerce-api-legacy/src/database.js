const sqlite3 = require('sqlite3');

const schema = `
    PRAGMA foreign_keys = ON;
    CREATE TABLE users (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, pass TEXT
    );
    CREATE TABLE courses (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, price REAL NOT NULL, active INTEGER NOT NULL
    );
    CREATE TABLE enrollments (
        id INTEGER PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        course_id INTEGER NOT NULL REFERENCES courses(id)
    );
    CREATE INDEX enrollment_users ON enrollments(user_id);
    CREATE INDEX enrollment_courses ON enrollments(course_id);
    CREATE TABLE payments (
        id INTEGER PRIMARY KEY,
        enrollment_id INTEGER NOT NULL REFERENCES enrollments(id),
        amount REAL NOT NULL, status TEXT NOT NULL
    );
    CREATE INDEX enrollment_payments ON payments(enrollment_id);
    CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME);

    INSERT INTO users (name, email) VALUES ('Leonan', 'leonan@fullcycle.com.br');
    INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1);
    INSERT INTO enrollments (user_id, course_id) VALUES (1, 1);
    INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID');
`;

async function createDatabase() {
    const db = new sqlite3.Database(':memory:');
    const { promisify } = require('node:util');
    const exec = promisify(db.exec.bind(db));
    const get = promisify(db.get.bind(db));
    const all = promisify(db.all.bind(db));
    const close = promisify(db.close.bind(db));

    function run(sql, params = []) {
        return new Promise((resolve, reject) => {
            db.run(sql, params, function (err) {
                if (err) return reject(err);
                resolve(this.lastID);
            });
        });
    }

    async function transaction(work) {
        await exec('BEGIN IMMEDIATE');
        try {
            const result = await work();
            await exec('COMMIT');
            return result;
        } catch (error) {
            await exec('ROLLBACK');
            throw error;
        }
    }

    // Every request shares this in-memory connection, including reads during a checkout.
    let pending = Promise.resolve();
    function exclusive(work) {
        const result = pending.then(work);
        pending = result.catch(() => {});
        return result;
    }

    await exec(schema);
    return { get, all, run, exec, transaction, exclusive, close };
}

module.exports = { createDatabase };
