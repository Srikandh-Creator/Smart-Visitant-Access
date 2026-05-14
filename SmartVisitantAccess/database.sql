CREATE TABLE visitors (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  age INT NOT NULL,
  email VARCHAR(255) NOT NULL,
  purpose VARCHAR(255) NOT NULL,
  photo LONGBLOB,  -- Add this line to store the photo
  mode_of_registration VARCHAR(255),  -- Add this line to store the mode of registration
  checkin_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Add this line to store the check-in time
  checkout_time TIMESTAMP,  -- Add this line to store the check-out time
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE softcopies (
  id INT AUTO_INCREMENT PRIMARY KEY,
  filename VARCHAR(255) NOT NULL,
  extracted_text TEXT NOT NULL,
  photo LONGBLOB,  -- Add this line to store the photo
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE hardcopy_documents (
  id INT AUTO_INCREMENT PRIMARY KEY,
  extracted_text TEXT,
  photo LONGBLOB,  -- Add this line to store the photo
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);