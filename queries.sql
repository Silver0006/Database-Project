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


