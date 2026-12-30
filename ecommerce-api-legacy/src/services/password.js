const { randomBytes, scrypt } = require('node:crypto');
const derive = require('node:util').promisify(scrypt);

module.exports = async function hashPassword(password) {
    if (password === undefined) return null;
    const salt = randomBytes(16);
    const options = { N: 32768, r: 8, p: 3, maxmem: 64 * 1024 * 1024 };
    const hash = await derive(password, salt, 64, options);
    return ['scrypt', options.N, options.r, options.p, salt.toString('base64'), hash.toString('base64')].join('$');
};
