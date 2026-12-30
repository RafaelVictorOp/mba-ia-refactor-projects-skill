function findByEmail(db, email) {
    return db.get('SELECT id FROM users WHERE email = ?', [email]);
}

function create(db, name, email, passwordHash) {
    return db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
}

function remove(db, id) {
    return db.run('DELETE FROM users WHERE id = ?', [id]);
}

module.exports = { findByEmail, create, remove };
