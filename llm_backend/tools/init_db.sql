CREATE TABLE ragent_platform.`users` (
    id INTEGER NOT NULL AUTO_INCREMENT,
    username varchar(50) NOT NULL,
    email varchar(100) NOT NULL,
    password_hash varchar(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT NOW(), -- 添加 DEFAULT NOW()
    updated_at DATETIME NOT NULL DEFAULT NOW(), -- 添加 DEFAULT NOW()
    last_login DATETIME NULL, -- 改为 NULL，首次登录前为 NULL
    status varchar(20) NOT NULL DEFAULT 'active', -- 添加引号 'active'
    CONSTRAINT user_id PRIMARY KEY (id),
    CONSTRAINT username UNIQUE KEY (username),
    CONSTRAINT email UNIQUE KEY (email)
)
ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci
AUTO_INCREMENT=1;


CREATE TABLE ragent_platform.conversations (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT NOW(),
    updated_at DATETIME NOT NULL DEFAULT NOW(),
    status VARCHAR(20) NOT NULL DEFAULT 'ongoing',
    dialogue_type ENUM('chat', 'agent', 'search', 'analysis') NOT NULL, -- 请根据实际业务调整枚举值
    title VARCHAR(100) NOT null,
    CONSTRAINT pk_conversations PRIMARY KEY (id),
    CONSTRAINT fk_conversations_user_id FOREIGN KEY (user_id) REFERENCES `user`(id) ON DELETE CASCADE, -- 建议使用 ON DELETE CASCADE
    INDEX idx_conversations_user_id (user_id) -- 为 user_id 创建索引
)
ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci
AUTO_INCREMENT=1;



CREATE TABLE ragent_platform.messages (
    id INTEGER NOT NULL AUTO_INCREMENT,
    conversation_id INTEGER NOT NULL,
    sender VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT NOW(),
    message_type VARCHAR(20) NOT NULL DEFAULT 'text', -- 'text', 'image', 'file' 等
    CONSTRAINT pk_messages PRIMARY KEY (id),
    CONSTRAINT fk_messages_conversation_id FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    INDEX idx_messages_conversation_id (conversation_id), -- 按对话查询消息
    INDEX idx_messages_created_at (created_at)            -- 按时间排序
)
ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci
AUTO_INCREMENT=1;



CREATE TABLE ragent_platform.knowledge_documents (
    id INTEGER NOT NULL AUTO_INCREMENT,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    content LONGTEXT NOT NULL,
    source_url VARCHAR(500) NULL,
    file_path VARCHAR(500) NULL,
    created_at DATETIME NOT NULL DEFAULT NOW(),
    updated_at DATETIME NOT NULL DEFAULT NOW(),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    metadata_json JSON NULL,
    CONSTRAINT pk_knowledge_documents PRIMARY KEY (id),
    CONSTRAINT fk_knowledge_documents_user_id FOREIGN KEY (user_id) REFERENCES `user`(id) ON DELETE CASCADE,
    INDEX idx_knowledge_documents_user_id (user_id),
    INDEX idx_knowledge_documents_status (status),
    FULLTEXT INDEX ftidx_knowledge_documents_content (content) -- 全文索引，用于内容搜索
)
ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_0900_ai_ci
AUTO_INCREMENT=1;

