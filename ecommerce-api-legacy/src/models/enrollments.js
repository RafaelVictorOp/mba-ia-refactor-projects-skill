function activeCourse(db, id) {
    return db.get('SELECT id, price FROM courses WHERE id = ? AND active = 1', [id]);
}

function recordPurchase(db, userId, course) {
    return db.transaction(async () => {
        const id = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, course.id]);
        await db.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, 'PAID')", [id, course.price]);
        await db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
            [`Checkout curso ${course.id} por ${userId}`]);
        return id;
    });
}

module.exports = { activeCourse, recordPurchase };
