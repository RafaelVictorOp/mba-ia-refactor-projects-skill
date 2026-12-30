const express = require('express');
const loadConfig = require('./config');
const { createDatabase } = require('./database');
const controllers = require('./controllers/lms');
const routes = require('./routes');
const requireAdmin = require('./middlewares/admin');
const errorHandler = require('./middlewares/errors');

function createApp(db, config) {
    const app = express();
    app.use(express.json());
    app.use('/api', routes(controllers(db), requireAdmin(config.adminToken)));
    app.use(errorHandler);
    return app;
}

async function start() {
    const config = loadConfig();
    const db = await createDatabase();
    const server = createApp(db, config).listen(config.port, () => {
        console.log(`LMS rodando na porta ${server.address().port}`);
    });
    return server;
}

if (require.main === module) {
    start().catch(() => {
        console.error('Erro ao iniciar a API. Verifique a configuração e o banco.');
        process.exitCode = 1;
    });
}

module.exports = { createApp, start };
