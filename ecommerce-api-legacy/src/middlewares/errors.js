const AppError = require('../errors');

const errors = {
    INVALID: [400, 'Bad Request'],
    COURSE: [404, 'Curso não encontrado'],
    DENIED: [400, 'Pagamento recusado'],
    UNAUTHORIZED: [401, 'Não autorizado'],
    UNCONFIGURED: [503, 'Acesso administrativo indisponível']
};

module.exports = function errorHandler(error, req, res, next) {
    if (res.headersSent) return next(error);
    const response = error instanceof AppError && errors[error.code];
    if (response) return res.status(response[0]).send(response[1]);
    if (error.type === 'entity.parse.failed') return res.status(400).send('Bad Request');
    if (error.status === 413) return res.status(413).send('Payload Too Large');
    if (error.status === 415) return res.status(415).send('Unsupported Media Type');
    console.error('Falha interna na API', req.method, req.route?.path);
    res.status(500).send('Erro DB');
};
