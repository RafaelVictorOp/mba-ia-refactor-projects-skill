module.exports = function loadConfig(env = process.env) {
    const port = Number(env.PORT ?? 3000);
    if (!Number.isInteger(port) || port < 0 || port > 65535) throw new Error('PORT inválida');
    const adminToken = env.ADMIN_TOKEN;
    if (adminToken && !/^[A-Za-z0-9._~-]{32,256}$/.test(adminToken)) {
        throw new Error('ADMIN_TOKEN inválido. Use um token aleatório de pelo menos 32 caracteres.');
    }
    return { port, adminToken };
};
