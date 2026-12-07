CREATE TABLE IF NOT EXISTS building(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    address VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS classroom(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    building INTEGER NOT NULL,
    room_number SMALLINT NOT NULL,
    capacity SMALLINT NOT NULL,
    FOREIGN KEY (building) REFERENCES building(id)
);

CREATE TABLE IF NOT EXISTS time_slot(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL
);

CREATE TABLE IF NOT EXISTS department(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    building INTEGER NOT NULL,
    budget DECIMAL(14,2) NOT NULL,
    FOREIGN KEY (building) REFERENCES building(id)
);

CREATE TABLE IF NOT EXISTS instructor(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    dept INTEGER NOT NULL,
    salary DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (dept) REFERENCES department(id)
);

CREATE TABLE IF NOT EXISTS student(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    dept INTEGER NOT NULL,
    FOREIGN KEY (dept) REFERENCES department(id)
);

CREATE TABLE IF NOT EXISTS advisors(
    instructor_id INTEGER NOT NULL, 
    student_id INTEGER NOT NULL,
    PRIMARY KEY (instructor_id, student_id),
    FOREIGN KEY (instructor_id) REFERENCES instructor(id),
    FOREIGN KEY (student_id) REFERENCES student(id)
);

CREATE TABLE IF NOT EXISTS account(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    instructor_id INTEGER,
    student_id INTEGER,
    flags TINYINT,
    FOREIGN KEY (instructor_id) REFERENCES instructor(id),
    FOREIGN KEY (student_id) REFERENCES student(id),
    CHECK ((instructor_id IS NOT NULL AND student_id IS NULL) OR (instructor_id IS NULL AND student_id IS NOT NULL) OR (flags & 1 != 0))
);

CREATE TABLE IF NOT EXISTS course(
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    dept INTEGER NOT NULL,
    credits DECIMAL(4,2) NOT NULL,
    FOREIGN KEY (dept) REFERENCES department(id)
);

CREATE TABLE IF NOT EXISTS prereq(
    required_id INTEGER NOT NULL,
    desired_id INTEGER NOT NULL,
    PRIMARY KEY (required_id, desired_id),
    FOREIGN KEY (required_id) REFERENCES course(id),
    FOREIGN KEY (desired_id) REFERENCES course(id),
    CHECK(required_id <> desired_id)
);

CREATE TABLE IF NOT EXISTS section(
    id INTEGER PRIMARY KEY,
    year SMALLINT NOT NULL,
    semester CHAR(6) NOT NULL,
    classroom_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    FOREIGN KEY (classroom_id) REFERENCES classroom(id),
    FOREIGN KEY (course_id) REFERENCES course(id)
);

CREATE TABLE IF NOT EXISTS scheduled(
    section_id INTEGER NOT NULL, 
    time_id INTEGER NOT NULL,
    PRIMARY KEY (section_id, time_id),
    FOREIGN KEY (section_id) REFERENCES section(id),
    FOREIGN KEY (time_id) REFERENCES time_slot(id)
);

CREATE TABLE IF NOT EXISTS teaches(
    instructor_id INTEGER NOT NULL, 
    section_id INTEGER NOT NULL, 
    PRIMARY KEY (instructor_id, section_id),
    FOREIGN KEY (instructor_id) REFERENCES instructor(id),
    FOREIGN KEY (section_id) REFERENCES section(id)
);

CREATE TABLE IF NOT EXISTS takes(
    section_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    grade CHAR(3) NOT NULL,
    PRIMARY KEY (section_id, student_id),
    FOREIGN KEY (section_id) REFERENCES section(id),
    FOREIGN KEY (student_id) REFERENCES student(id)
);
