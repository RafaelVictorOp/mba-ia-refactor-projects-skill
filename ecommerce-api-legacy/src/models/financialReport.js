// Select one payment per enrollment, including when there have been retries.
const query = `
    WITH first_payment AS (
        SELECT enrollment_id, MIN(id) AS id FROM payments GROUP BY enrollment_id
    )
    SELECT c.id AS course_id, c.title, e.id AS enrollment_id, u.name, p.amount, p.status
    FROM courses c
    LEFT JOIN enrollments e ON e.course_id = c.id
    LEFT JOIN users u ON u.id = e.user_id
    LEFT JOIN first_payment f ON f.enrollment_id = e.id
    LEFT JOIN payments p ON p.id = f.id
    ORDER BY c.id, e.id
`;

module.exports = async function financialReport(db) {
    const courses = new Map();
    for (const row of await db.all(query)) {
        if (!courses.has(row.course_id)) {
            courses.set(row.course_id, { course: row.title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const course = courses.get(row.course_id);
        course.students.push({ student: row.name ?? 'Unknown', paid: row.amount ?? 0 });
        if (row.status === 'PAID') course.revenue += row.amount;
    }
    return [...courses.values()];
};
