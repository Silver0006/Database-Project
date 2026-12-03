-- Initialization

-- Add building
INSERT INTO building VALUES
    (
        1,
        'Aeronautics and Engineering building',
        '1400 Lester A Lefton Esplanade, Kent, OH 44242'
    ),
    (
        2,
        'Math and Sciences building',
        '1300, Lester A Lefton Esplanade, Kent, OH 44243'
    );

-- Add classroom
INSERT INTO classroom VALUES (
    1,
    1, -- Aeronautics and Engineering building
    52,
    40
);

-- Add time/date class will take place
INSERT INTO time_slot VALUES (
    1,
    '2026-11-24',
    '11:00:00',
    '12:15:00'
);

-- Add computer science department
INSERT INTO department VALUES (
    1,
    'Computer Science',
    2,
    8675309.75
);

-- Add instructor
INSERT INTO instructor VALUES (
    1,
    'Giovanni',
    'Villalobos Herrera',
    1,
    90000
);

-- Add students
INSERT INTO student VALUES
    (
        1,
        'Randy',
        'Truong',
        1
    ),
    (
        2,
        'Aidan',
        'Marias',
        1
    );

-- Add advisors listing
INSERT INTO advisors VALUES (1, 1);

-- Add instructor account
INSERT INTO account (id, email, password, instructor_id) VALUES (
    1,
    'gvillalo@kent.edu',
    '$2y$04$o6yiyYaornbLC9yDmDT.yuoBwjcKCmv5RpdLefKYHYwSuye1mzO6q',
    1
);

-- Add Introduction to Database course
INSERT INTO course VALUES
    (
        1,
        'CS2',
        1,
        3
    ),
    (
        2,
        'Introduction to Databases',
        1,
        3
    );

-- Adds CS2 as prereq for Intro to Database
INSERT INTO prereq VALUES (1, 2);

-- Sets up section 
INSERT INTO section VALUES (
    1,
    2026,
    'Fall',
    1,
    2
);

-- Links section to a date/time
INSERT INTO scheduled VALUES (1, 1);

-- Sets Giovanni to teach Intro to databases
INSERT INTO teaches VALUES (1, 1);

-- Sets what classes students are taking and their grade
-- Enrollment
INSERT INTO takes VALUES (1, 1, 'A+'), (1, 2, 'A+');

-- READ

-- Read section
SELECT * from section;

-- Read instructors
SELECT * from instructor;

-- Read student
SELECT * from student;

-- List the students that are in databases
SELECT DISTINCT stu.first_name, stu.last_name FROM student stu
JOIN takes t ON stu.id = t.student_id
JOIN section s ON s.id = t.section_id
JOIN course c ON c.ID = s.course_id
WHERE c.id = 2;

-- List the classes that a student is taking, who their instructor is and their grade.
SELECT DISTINCT c.name, t.grade, ins.first_name, ins.last_name FROM student stu
JOIN takes t ON stu.id = t.student_id
JOIN section s ON s.id = t.section_id
JOIN course c ON c.ID = s.course_id
JOIN teaches tea ON tea.section_id = s.id
JOIN instructor ins ON ins.id = tea.instructor_id
WHERE stu.id = 1;

-- Stored Procedures
DELIMITER //

-- Student

CREATE PROCEDURE stu_create(IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER)
BEGIN
    INSERT INTO student (first_name, last_name, dept) VALUES
        (
            f_name,
            l_name,
            newDept
        );
END //

CREATE PROCEDURE stu_read(IN stu_id INTEGER)
BEGIN
    SELECT * FROM student
    WHERE id = stu_id;
END //

CREATE PROCEDURE stu_readAll()
BEGIN
    SELECT * FROM student;
END //

CREATE PROCEDURE stu_readClasses(IN stu_id INTEGER)
BEGIN
    SELECT DISTINCT c.name, t.grade, ins.first_name, ins.last_name FROM student stu
    JOIN takes t ON stu.id = t.student_id
    JOIN section s ON s.id = t.section_id
    JOIN course c ON c.id = s.course_id
    JOIN teaches tea ON tea.section_id = s.id
    JOIN instructor ins ON ins.id = tea.instructor_id
    WHERE stu.id = stu_id;
END //

CREATE PROCEDURE stu_update(IN stu_id INTEGER, IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER)
BEGIN
    UPDATE student
    SET first_name = f_name, last_name = l_name, dept = newDept
    WHERE id = stu_id;
END //

CREATE PROCEDURE stu_updateGrade(IN stu_id INTEGER, IN sec_id INTEGER, IN newGrade VARCHAR(3))
BEGIN
    UPDATE takes
    SET grade = newGrade
    WHERE student_id = stu_id AND section_id = sec_id;
END //

CREATE PROCEDURE stu_delete(IN stu_id INTEGER)
BEGIN
    DELETE FROM student
    WHERE id = stu_id;
END //

CREATE PROCEDURE stu_enroll(IN sec_id INTEGER, IN stu_id INTEGER, in newGrade CHAR(3))
BEGIN
    INSERT INTO takes VALUES (sec_id, stu_id, newGrade);
END //

CREATE PROCEDURE stu_drop(IN stu_id INTEGER, IN sec_id INTEGER)
BEGIN
    DELETE FROM takes
    WHERE student_id = stu_id AND section_id = sec_id;
END //

-- Instructor

CREATE PROCEDURE ins_create(IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    INSERT INTO instructor (first_name, last_name, dept, salary) VALUES (
        f_name,
        l_name,
        newDept,
        newSalary
    );
END //

CREATE PROCEDURE ins_readAll()
BEGIN
    SELECT * FROM instructor;
END //

CREATE PROCEDURE ins_read(IN ins_id INTEGER)
BEGIN
    SELECT * FROM instructor
    WHERE id = ins_id;
END //

CREATE PROCEDURE ins_readClasses(IN ins_id INTEGER)
BEGIN
    SELECT DISTINCT c.name, s.year, s.semester FROM instructor ins
    JOIN teaches t ON t.instructor_id = ins.id
    JOIN section s ON s.id = t.section_id
    JOIN course c ON c.id = s.course_id
    WHERE ins.id = ins_id;
END //

CREATE PROCEDURE ins_update(IN ins_id INTEGER, IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    UPDATE instructor
    SET first_name = f_name, last_name = l_name, dept = newDept, salary = newSalary
    WHERE id = ins_id;
END //

CREATE PROCEDURE ins_updateSalary(IN ins_id INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    UPDATE instructor
    SET salary = newSalary
    WHERE id = ins_id;
END //

CREATE PROCEDURE ins_delete(IN ins_id INTEGER)
BEGIN
    DELETE FROM instructor
    WHERE id = ins_id;
END //

CREATE PROCEDURE ins_teach(IN ins_id INTEGER, IN sec_id INTEGER)
BEGIN
    INSERT INTO teaches VALUES (ins_id, sec_id);
END //

-- Section

CREATE PROCEDURE sec_create(IN newYear SMALLINT, IN newSemester CHAR(6), IN newClassroom INTEGER, IN newCourse INTEGER)
BEGIN
    INSERT INTO section (year, semester, classroom_id, course_id) VALUES (
        newYear,
        newSemester,
        newClassroom,
        newCourse
    );
END //

CREATE PROCEDURE sec_readAll()
BEGIN
    SELECT * FROM section;
END //

CREATE PROCEDURE sec_read(IN sec_id INTEGER)
BEGIN
    SELECT * FROM section
    WHERE id = sec_id;
END //

CREATE PROCEDURE sec_update(IN sec_id INTEGER, IN newYear SMALLINT, IN newSemester CHAR(6), IN newClassroom INTEGER, IN newCourse INTEGER)
BEGIN
    UPDATE section
    SET year = newYear, semester = newSemester, classroom_id = newClassroom, course_id = newCourse
    WHERE id = sec_id;
END //

CREATE PROCEDURE sec_delete(IN sec_id INTEGER)
BEGIN
    DELETE FROM section
    WHERE id = sec_id;
END //

DELIMITER ;
