const AppError = require('../errors');
const { timingSafeEqual } = require('node:crypto');

module.exports = function requireAdmin(token) {
    const expected = Buffer.from(token || '');
    return (req, res, next) => {
        if (!expected.length) return next(new AppError('UNCONFIGURED'));
        const match = /^Bearer ([A-Za-z0-9._~-]{32,256})$/i.exec(req.get('Authorization') || '');
        const received = Buffer.from(match?.[1] || '');
        if (received.length !== expected.length || !timingSafeEqual(received, expected)) {
            res.set('WWW-Authenticate', 'Bearer');
            return next(new AppError('UNAUTHORIZED'));
        }
        next();
    };
};
