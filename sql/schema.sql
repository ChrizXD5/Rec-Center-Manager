USE reccenter;

CREATE TABLE Users (
    user_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(254) NOT NULL,
    birthday DATE NOT NULL,
    membership_start_date DATE NULL,
    membership_end_date DATE NULL,
    waiver_signed BOOLEAN NOT NULL DEFAULT FALSE,
    admin_notes TEXT NULL,

    PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_waiver CHECK (waiver_signed IN (0, 1)),
    CONSTRAINT chk_users_membership CHECK (
        (membership_start_date IS NULL AND membership_end_date IS NULL)
        OR
        (membership_start_date IS NOT NULL
         AND membership_end_date IS NOT NULL
         AND membership_end_date >= membership_start_date)
    )
);

CREATE TABLE Equipment (
    equipment_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    equipment_type VARCHAR(50) NOT NULL,
    rentable_length_minutes INT UNSIGNED NOT NULL,
    service_status VARCHAR(20) NOT NULL DEFAULT 'serviceable',

    PRIMARY KEY (equipment_id),
    CONSTRAINT chk_equipment_duration CHECK (rentable_length_minutes > 0),
    CONSTRAINT chk_equipment_service CHECK (
        service_status IN ('serviceable', 'maintenance', 'retired')
    )
);

CREATE TABLE Spaces (
    space_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    space_name VARCHAR(100) NOT NULL,
    space_type VARCHAR(50) NOT NULL,

    PRIMARY KEY (space_id),
    CONSTRAINT uq_spaces_name UNIQUE (space_name)
);

CREATE TABLE EquipmentCheckout (
    checkout_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id INT UNSIGNED NOT NULL,
    equipment_id INT UNSIGNED NOT NULL,
    checkout_time DATETIME NOT NULL,
    return_time DATETIME NULL,

    PRIMARY KEY (checkout_id),
    CONSTRAINT fk_checkout_user FOREIGN KEY (user_id)
        REFERENCES Users (user_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_checkout_equipment FOREIGN KEY (equipment_id)
        REFERENCES Equipment (equipment_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_checkout_return CHECK (
        return_time IS NULL OR return_time >= checkout_time
    ),
    CONSTRAINT uq_checkout_open_equipment UNIQUE
        ((CASE WHEN return_time IS NULL THEN equipment_id ELSE NULL END))
);

CREATE TABLE Reservations (
    reservation_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id INT UNSIGNED NOT NULL,
    space_id INT UNSIGNED NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,

    PRIMARY KEY (reservation_id),
    CONSTRAINT fk_reservations_user FOREIGN KEY (user_id)
        REFERENCES Users (user_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_reservations_space FOREIGN KEY (space_id)
        REFERENCES Spaces (space_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_reservations_times CHECK (end_time > start_time)
);

CREATE TABLE CheckInLog (
    log_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id INT UNSIGNED NOT NULL,
    checkin_time DATETIME NOT NULL,
    checkout_time DATETIME NULL,

    PRIMARY KEY (log_id),
    CONSTRAINT fk_checkin_user FOREIGN KEY (user_id)
        REFERENCES Users (user_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT chk_checkin_times CHECK (
        checkout_time IS NULL OR checkout_time >= checkin_time
    ),
    CONSTRAINT uq_checkin_open_user UNIQUE
        ((CASE WHEN checkout_time IS NULL THEN user_id ELSE NULL END))
);
