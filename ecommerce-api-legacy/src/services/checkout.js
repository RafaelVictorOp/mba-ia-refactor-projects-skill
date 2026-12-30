const AppError = require('../errors');
const users = require('../models/users');
const { activeCourse, recordPurchase } = require('../models/enrollments');
const hashPassword = require('./password');

module.exports = function checkout(db, { name, email, password, courseId, card }) {
    return db.exclusive(async () => {
        const course = await activeCourse(db, courseId);
        if (!course) throw new AppError('COURSE');

        // A refused payment still registers the student, as in the original API.
        const user = await users.findByEmail(db, email);
        const userId = user?.id ?? await users.create(db, name, email, await hashPassword(password));
        if (!card.startsWith('4')) throw new AppError('DENIED');
        return recordPurchase(db, userId, course);
    });
};
