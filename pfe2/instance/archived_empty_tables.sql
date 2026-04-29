-- Archived empty tables schema (created 20260218161735)
BEGIN TRANSACTION;
-- TABLE: booking_session
CREATE TABLE booking_session (
	id INTEGER NOT NULL, 
	requester_id INTEGER NOT NULL, 
	responsible_id INTEGER NOT NULL, 
	status VARCHAR(20), 
	scheduled_time DATETIME, 
	user_rating INTEGER, 
	res_rating INTEGER, 
	user_comment TEXT, 
	res_comment TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requester_id) REFERENCES user (id), 
	FOREIGN KEY(responsible_id) REFERENCES user (id)
);

-- TABLE: comment
CREATE TABLE comment (
	id INTEGER NOT NULL, 
	content TEXT NOT NULL, 
	timestamp DATETIME, 
	user_id INTEGER NOT NULL, 
	publication_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(publication_id) REFERENCES publication (id)
);

-- TABLE: group_member
CREATE TABLE group_member (
	id INTEGER NOT NULL, 
	group_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	joined_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(group_id) REFERENCES "group" (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);

-- TABLE: group_message
CREATE TABLE group_message (
	id INTEGER NOT NULL, 
	group_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	content TEXT NOT NULL, 
	file_path VARCHAR(200), 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(group_id) REFERENCES "group" (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);

-- TABLE: like
CREATE TABLE "like" (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	publication_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(publication_id) REFERENCES publication (id)
);

-- TABLE: message
CREATE TABLE message (
	id INTEGER NOT NULL, 
	sender_id INTEGER NOT NULL, 
	receiver_id INTEGER NOT NULL, 
	content TEXT, 
	file_path VARCHAR(200), 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sender_id) REFERENCES user (id), 
	FOREIGN KEY(receiver_id) REFERENCES user (id)
);

-- TABLE: report
CREATE TABLE report (
	id INTEGER NOT NULL, 
	reporter_id INTEGER NOT NULL, 
	reported_user_id INTEGER, 
	reported_publication_id INTEGER, 
	reason TEXT NOT NULL, 
	status VARCHAR(20), 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(reporter_id) REFERENCES user (id), 
	FOREIGN KEY(reported_user_id) REFERENCES user (id), 
	FOREIGN KEY(reported_publication_id) REFERENCES publication (id)
);

-- TABLE: session_request
CREATE TABLE session_request (
	id INTEGER NOT NULL, 
	calendar_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	status VARCHAR(20), 
	requested_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(calendar_id) REFERENCES calendar (id), 
	FOREIGN KEY(user_id) REFERENCES user (id)
);

-- TABLE: skill_request
CREATE TABLE skill_request (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	skill_name VARCHAR(100) NOT NULL, 
	skill_description TEXT, 
	status VARCHAR(20), 
	reason TEXT, 
	created_at DATETIME, 
	reviewed_at DATETIME, 
	reviewed_by INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(reviewed_by) REFERENCES user (id)
);

COMMIT;
