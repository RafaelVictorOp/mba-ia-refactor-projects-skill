const test = require('node:test');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const path = require('node:path');

// Run the real entry point with an ephemeral loopback port and isolated SQLite state.
async function startApi(t) {
    const token = require('node:crypto').randomBytes(32).toString('hex');
    const child = spawn(process.execPath, ['-e', `
        const http = require('node:http');
        const listen = http.Server.prototype.listen;
        http.Server.prototype.listen = function (port, ready) {
            return listen.call(this, 0, '127.0.0.1', () => {
                ready();
                process.send(this.address().port);
            });
        };
        require('./src/app').start();
    `], { env: { ...process.env, ADMIN_TOKEN: token }, cwd: path.resolve(__dirname, '..'), stdio: ['ignore', 'ignore', 'inherit', 'ipc'] });
    t.after(async () => {
        if (child.kill()) await once(child, 'exit');
    });
    const [port] = await once(child, 'message', { signal: AbortSignal.timeout(5000) });

    async function request(method, route, status, expected, body) {
        const response = await fetch(`http://127.0.0.1:${port}/api/${route}`, {
            method,
            headers: {
                'Content-Type': 'application/json',
                ...(method === 'POST' ? {} : { Authorization: 'Bearer ' + token })
            },
            body: JSON.stringify(body),
            signal: AbortSignal.timeout(5000)
        });
        assert.equal(response.status, status);
        const isText = typeof expected === 'string';
        assert.equal(response.headers.get('content-type').split(';')[0], isText ? 'text/html' : 'application/json');
        if (isText) return assert.equal(await response.text(), expected);
        const actual = await response.json();
        if (Array.isArray(expected)) {
            // The old API used callback completion order. Compare content independently.
            for (const course of actual) course.students.sort((a, b) => a.student.localeCompare(b.student));
            actual.sort((a, b) => a.course.localeCompare(b.course));
        }
        assert.deepEqual(actual, expected);
    }

    for (const [method, route] of [['GET', 'admin/financial-report'], ['DELETE', 'users/1']]) {
        for (const headers of [{}, { Authorization: 'Bearer ' + 'x'.repeat(token.length) }]) {
            const response = await fetch(`http://127.0.0.1:${port}/api/${route}`, { method, headers });
            assert.equal(response.status, 401);
        }
    }
    return {
        checkout: (body, status, expected) => request('POST', 'checkout', status, expected, body),
        report: expected => request('GET', 'admin/financial-report', 200, expected),
        remove: id => request('DELETE', 'users/' + id, 200,
            'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.')
    };
}

const purchase = { usr: 'Rita', eml: 'rita@example.test', c_id: 1, card: '4-test' };
const seed = { student: 'Leonan', paid: 997 };
const initial = [
    { course: 'Clean Architecture', revenue: 997, students: [seed] },
    { course: 'Docker', revenue: 0, students: [] }
];

test('invalid input and missing course leave the report unchanged', async t => {
    const api = await startApi(t);
    await api.checkout({}, 400, 'Bad Request');
    await api.checkout({ ...purchase, c_id: 999 }, 404, 'Curso não encontrado');
    await api.report(initial);
});

test('refusal retains user, accepted payments and deletion preserve history', async t => {
    const api = await startApi(t);
    await api.report(initial);
    await api.checkout({ ...purchase, card: '5-test' }, 400, 'Pagamento recusado');
    await api.report(initial);
    await api.checkout({ ...purchase, usr: 'Outro' }, 200, { msg: 'Sucesso', enrollment_id: 2 });
    await api.checkout({ ...purchase, usr: 'Tiago', eml: 't@example.test', c_id: 2, pwd: 'test' },
        200, { msg: 'Sucesso', enrollment_id: 3 });
    const purchased = student => [
        { course: 'Clean Architecture', revenue: 1994, students: [seed, { student, paid: 997 }] },
        { course: 'Docker', revenue: 497, students: [{ student: 'Tiago', paid: 497 }] }
    ];
    await api.report(purchased('Rita'));
    await api.remove(2);
    await api.report(purchased('Unknown'));
    await api.remove(999);
    await api.report(purchased('Unknown'));
});
