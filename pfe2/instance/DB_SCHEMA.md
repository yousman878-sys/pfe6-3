# Database schema snapshot (2026-02-18T16:27:18.040336)

## booking_session  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- requester_id : INTEGER  pk=0 notnull=1 default=None
- responsible_id : INTEGER  pk=0 notnull=1 default=None
- status : VARCHAR(20)  pk=0 notnull=0 default=None
- scheduled_time : DATETIME  pk=0 notnull=0 default=None
- user_rating : INTEGER  pk=0 notnull=0 default=None
- res_rating : INTEGER  pk=0 notnull=0 default=None
- user_comment : TEXT  pk=0 notnull=0 default=None
- res_comment : TEXT  pk=0 notnull=0 default=None


## calendar  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- responsible_id : INTEGER  pk=0 notnull=1 default=None
- skill_id : INTEGER  pk=0 notnull=1 default=None
- group_id : INTEGER  pk=0 notnull=0 default=None
- session_date : DATETIME  pk=0 notnull=1 default=None
- description : TEXT  pk=0 notnull=0 default=None
- location : VARCHAR(200)  pk=0 notnull=0 default=None
- max_participants : INTEGER  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None


## comment  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- content : TEXT  pk=0 notnull=1 default=None
- timestamp : DATETIME  pk=0 notnull=0 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- publication_id : INTEGER  pk=0 notnull=1 default=None


## group  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- name : VARCHAR(200)  pk=0 notnull=1 default=None
- description : TEXT  pk=0 notnull=0 default=None
- responsible_id : INTEGER  pk=0 notnull=1 default=None
- skill_id : INTEGER  pk=0 notnull=1 default=None
- max_members : INTEGER  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None


## group_member  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- group_id : INTEGER  pk=0 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- joined_at : DATETIME  pk=0 notnull=0 default=None


## group_message  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- group_id : INTEGER  pk=0 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- content : TEXT  pk=0 notnull=1 default=None
- file_path : VARCHAR(200)  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None


## like  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- publication_id : INTEGER  pk=0 notnull=1 default=None


## message  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- sender_id : INTEGER  pk=0 notnull=1 default=None
- receiver_id : INTEGER  pk=0 notnull=1 default=None
- content : TEXT  pk=0 notnull=0 default=None
- file_path : VARCHAR(200)  pk=0 notnull=0 default=None
- timestamp : DATETIME  pk=0 notnull=0 default=None


## notification  (rows: 10)

- id : INTEGER  pk=1 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- content : VARCHAR(200)  pk=0 notnull=1 default=None
- link : VARCHAR(200)  pk=0 notnull=0 default=None
- is_read : BOOLEAN  pk=0 notnull=0 default=None
- timestamp : DATETIME  pk=0 notnull=0 default=None


## publication  (rows: 1)

- id : INTEGER  pk=1 notnull=1 default=None
- title : VARCHAR(200)  pk=0 notnull=1 default=None
- content : TEXT  pk=0 notnull=1 default=None
- category : VARCHAR(50)  pk=0 notnull=0 default=None
- timestamp : DATETIME  pk=0 notnull=0 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- approved : BOOLEAN  pk=0 notnull=0 default=None
- approval_status : VARCHAR(20)  pk=0 notnull=0 default=None
- video_url : TEXT  pk=0 notnull=0 default=None


## publication_like  (rows: 0)

- id : INTEGER  pk=0 notnull=0 default=None
- user_id : INTEGER  pk=0 notnull=0 default=None
- publication_id : INTEGER  pk=0 notnull=0 default=None


## report  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- reporter_id : INTEGER  pk=0 notnull=1 default=None
- reported_user_id : INTEGER  pk=0 notnull=0 default=None
- reported_publication_id : INTEGER  pk=0 notnull=0 default=None
- reason : TEXT  pk=0 notnull=1 default=None
- status : VARCHAR(20)  pk=0 notnull=0 default=None
- timestamp : DATETIME  pk=0 notnull=0 default=None


## session_request  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- calendar_id : INTEGER  pk=0 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- status : VARCHAR(20)  pk=0 notnull=0 default=None
- requested_at : DATETIME  pk=0 notnull=0 default=None


## session_tab  (rows: 2)

- id : INTEGER  pk=1 notnull=1 default=None
- session_id : VARCHAR(100)  pk=0 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None
- last_activity : DATETIME  pk=0 notnull=0 default=None


## skill  (rows: 1)

- id : INTEGER  pk=1 notnull=1 default=None
- name : VARCHAR(100)  pk=0 notnull=1 default=None
- description : TEXT  pk=0 notnull=0 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- responsible_id : INTEGER  pk=0 notnull=0 default=None
- approved : BOOLEAN  pk=0 notnull=0 default=None
- approval_status : VARCHAR(20)  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None


## skill_request  (rows: 0)

- id : INTEGER  pk=1 notnull=1 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- skill_name : VARCHAR(100)  pk=0 notnull=1 default=None
- skill_description : TEXT  pk=0 notnull=0 default=None
- status : VARCHAR(20)  pk=0 notnull=0 default=None
- reason : TEXT  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None
- reviewed_at : DATETIME  pk=0 notnull=0 default=None
- reviewed_by : INTEGER  pk=0 notnull=0 default=None


## user  (rows: 2)

- id : INTEGER  pk=1 notnull=1 default=None
- username : VARCHAR(80)  pk=0 notnull=1 default=None
- email : VARCHAR(120)  pk=0 notnull=1 default=None
- password : VARCHAR(200)  pk=0 notnull=1 default=None
- role : VARCHAR(20)  pk=0 notnull=0 default=None
- is_responsible : BOOLEAN  pk=0 notnull=0 default=None
- profile_pic : VARCHAR(200)  pk=0 notnull=0 default=None
- bio : TEXT  pk=0 notnull=0 default=None
- skills : VARCHAR(500)  pk=0 notnull=0 default=None
- rating : FLOAT  pk=0 notnull=0 default=None
- availability_start : VARCHAR(5)  pk=0 notnull=0 default=None
- availability_end : VARCHAR(5)  pk=0 notnull=0 default=None


## user_group  (rows: 0)

- id : INTEGER  pk=0 notnull=0 default=None
- name : VARCHAR(200)  pk=0 notnull=0 default=None
- description : TEXT  pk=0 notnull=0 default=None
- responsible_id : INTEGER  pk=0 notnull=0 default=None
- skill_id : INTEGER  pk=0 notnull=0 default=None
- max_members : INTEGER  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=None


## user_skill  (rows: 1)

- id : INTEGER  pk=1 notnull=0 default=None
- user_id : INTEGER  pk=0 notnull=1 default=None
- skill_id : INTEGER  pk=0 notnull=0 default=None
- skill_name : VARCHAR(200)  pk=0 notnull=0 default=None
- created_at : DATETIME  pk=0 notnull=0 default=CURRENT_TIMESTAMP

