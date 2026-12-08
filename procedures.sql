-- Stored Procedures

-- Student

CREATE OR REPLACE PROCEDURE stu_create(IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER)
BEGIN
    INSERT INTO student (first_name, last_name, dept) VALUES
        (
            f_name,
            l_name,
            newDept
        );
END;

CREATE OR REPLACE PROCEDURE stu_read(IN stu_id INTEGER)
BEGIN
    SELECT * FROM student
    WHERE id = stu_id;
END;

CREATE OR REPLACE PROCEDURE stu_readAll()
BEGIN
    SELECT * FROM student;
END;

CREATE OR REPLACE PROCEDURE stu_readClasses(IN stu_id INTEGER)
BEGIN
    SELECT DISTINCT c.name, t.grade, ins.first_name, ins.last_name FROM student stu
    JOIN takes t ON stu.id = t.student_id
    JOIN section s ON s.id = t.section_id
    JOIN course c ON c.id = s.course_id
    JOIN teaches tea ON tea.section_id = s.id
    JOIN instructor ins ON ins.id = tea.instructor_id
    WHERE stu.id = stu_id;
END;

CREATE OR REPLACE PROCEDURE stu_update(IN stu_id INTEGER, IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER)
BEGIN
    UPDATE student
    SET first_name = f_name, last_name = l_name, dept = newDept
    WHERE id = stu_id;
END;

CREATE OR REPLACE PROCEDURE stu_updateGrade(IN stu_id INTEGER, IN sec_id INTEGER, IN newGrade VARCHAR(3))
BEGIN
    UPDATE takes
    SET grade = newGrade
    WHERE student_id = stu_id AND section_id = sec_id;
END;

CREATE OR REPLACE PROCEDURE stu_delete(IN stu_id INTEGER)
BEGIN
    DELETE FROM student
    WHERE id = stu_id;
END;

CREATE OR REPLACE PROCEDURE stu_enroll(IN sec_id INTEGER, IN stu_id INTEGER, in newGrade CHAR(3))
BEGIN
    INSERT INTO takes VALUES (sec_id, stu_id, newGrade);
END;

CREATE OR REPLACE PROCEDURE stu_drop(IN stu_id INTEGER, IN sec_id INTEGER)
BEGIN
    DELETE FROM takes
    WHERE student_id = stu_id AND section_id = sec_id;
END;

-- Instructor

CREATE OR REPLACE PROCEDURE ins_create(IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    INSERT INTO instructor (first_name, last_name, dept, salary) VALUES (
        f_name,
        l_name,
        newDept,
        newSalary
    );
END;

CREATE OR REPLACE PROCEDURE ins_readAll()
BEGIN
    SELECT * FROM instructor;
END;

CREATE OR REPLACE PROCEDURE ins_read(IN ins_id INTEGER)
BEGIN
    SELECT * FROM instructor
    WHERE id = ins_id;
END;

CREATE OR REPLACE PROCEDURE ins_readClasses(IN ins_id INTEGER)
BEGIN
    SELECT DISTINCT c.name, s.year, s.semester FROM instructor ins
    JOIN teaches t ON t.instructor_id = ins.id
    JOIN section s ON s.id = t.section_id
    JOIN course c ON c.id = s.course_id
    WHERE ins.id = ins_id;
END;

CREATE OR REPLACE PROCEDURE ins_update(IN ins_id INTEGER, IN f_name VARCHAR(50), IN l_name VARCHAR(50), IN newDept INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    UPDATE instructor
    SET first_name = f_name, last_name = l_name, dept = newDept, salary = newSalary
    WHERE id = ins_id;
END;

CREATE OR REPLACE PROCEDURE ins_updateSalary(IN ins_id INTEGER, IN newSalary DECIMAL(12,2))
BEGIN
    UPDATE instructor
    SET salary = newSalary
    WHERE id = ins_id;
END;

CREATE OR REPLACE PROCEDURE ins_delete(IN ins_id INTEGER)
BEGIN
    DELETE FROM instructor
    WHERE id = ins_id;
END;

CREATE OR REPLACE PROCEDURE ins_teach(IN ins_id INTEGER, IN sec_id INTEGER)
BEGIN
    INSERT INTO teaches VALUES (ins_id, sec_id);
END;

-- Section

CREATE OR REPLACE PROCEDURE sec_create(IN newYear SMALLINT, IN newSemester CHAR(6), IN newClassroom INTEGER, IN newCourse INTEGER)
BEGIN
    INSERT INTO section (year, semester, classroom_id, course_id) VALUES (
        newYear,
        newSemester,
        newClassroom,
        newCourse
    );
END;

CREATE OR REPLACE PROCEDURE sec_readAll()
BEGIN
    SELECT * FROM section;
END;

CREATE OR REPLACE PROCEDURE sec_read(IN sec_id INTEGER)
BEGIN
    SELECT * FROM section
    WHERE id = sec_id;
END;

CREATE OR REPLACE PROCEDURE sec_update(IN sec_id INTEGER, IN newYear SMALLINT, IN newSemester CHAR(6), IN newClassroom INTEGER, IN newCourse INTEGER)
BEGIN
    UPDATE section
    SET year = newYear, semester = newSemester, classroom_id = newClassroom, course_id = newCourse
    WHERE id = sec_id;
END;

CREATE OR REPLACE PROCEDURE sec_delete(IN sec_id INTEGER)
BEGIN
    DELETE FROM section
    WHERE id = sec_id;
END;

