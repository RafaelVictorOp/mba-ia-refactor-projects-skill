const checkout = require('../services/checkout');
const financialReport = require('../models/financialReport');
const users = require('../models/users');
const AppError = require('../errors');

function positiveId(value) {
    const id = typeof value === 'string' && /^\d+$/.test(value) ? Number(value) : value;
    if (!Number.isSafeInteger(id) || id <= 0) throw new AppError('INVALID');
    return id;
}

function checkoutInput({ usr, eml, pwd, c_id, card }) {
    if (typeof usr !== 'string' || !usr.trim() || usr.length > 150 ||
        typeof eml !== 'string' || eml.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(eml) ||
        typeof card !== 'string' || !card.trim() || card.length > 128 ||
        (pwd !== undefined && (typeof pwd !== 'string' || !pwd.length || pwd.length > 256))) {
        throw new AppError('INVALID');
    }
    return { name: usr, email: eml, password: pwd, courseId: positiveId(c_id), card };
}

module.exports = function controllers(db) {
    return {
        async checkout(req, res) {
            const id = await checkout(db, checkoutInput(req.body || {}));
            res.status(200).json({ msg: 'Sucesso', enrollment_id: id });
        },
        async report(req, res) {
            res.json(await db.exclusive(() => financialReport(db)));
        },
        async remove(req, res) {
            const id = positiveId(req.params.id);
            await db.exclusive(() => users.remove(db, id));
            res.send('Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.');
        }
    };
};
