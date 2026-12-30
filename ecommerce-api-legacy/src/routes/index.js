const { Router } = require('express');

// Express 4 needs explicit forwarding of rejected promises.
const handle = action => (req, res, next) => action(req, res).catch(next);

module.exports = function routes(controller, admin) {
    const router = Router();
    router.post('/checkout', handle(controller.checkout));
    router.get('/admin/financial-report', admin, handle(controller.report));
    router.delete('/users/:id', admin, handle(controller.remove));
    return router;
};
