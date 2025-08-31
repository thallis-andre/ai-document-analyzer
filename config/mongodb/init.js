// MongoDB initialization script
// This script runs when MongoDB container starts for the first time

db = db.getSiblingDB('document_analyzer');

// Create collections with validation
db.createCollection('logs', {
    validator: {
        $jsonSchema: {
            bsonType: 'object',
            required: ['request_id', 'user_id', 'timestamp'],
            properties: {
                request_id: {
                    bsonType: 'string',
                    description: 'Unique identifier for the request'
                },
                user_id: {
                    bsonType: 'string',
                    description: 'User who made the request'
                },
                timestamp: {
                    bsonType: 'date',
                    description: 'When the request was made'
                },
                query: {
                    bsonType: ['string', 'null'],
                    description: 'Query string if provided'
                },
                result: {
                    bsonType: 'object',
                    description: 'Result of the processing'
                },
                processing_time: {
                    bsonType: ['double', 'null'],
                    description: 'Time taken to process in seconds'
                },
                files_processed: {
                    bsonType: 'int',
                    description: 'Number of files processed'
                },
                success: {
                    bsonType: 'bool',
                    description: 'Whether the request was successful'
                },
                error_message: {
                    bsonType: ['string', 'null'],
                    description: 'Error message if failed'
                }
            }
        }
    }
});

// Create indexes for better query performance
db.logs.createIndex({ "request_id": 1 }, { unique: true });
db.logs.createIndex({ "user_id": 1, "timestamp": -1 });
db.logs.createIndex({ "timestamp": -1 });
db.logs.createIndex({ "success": 1 });

// Insert sample data for testing (optional)
db.logs.insertOne({
    request_id: "00000000-0000-0000-0000-000000000000",
    user_id: "system",
    timestamp: new Date(),
    query: null,
    result: {
        message: "Database initialized successfully"
    },
    processing_time: 0.001,
    files_processed: 0,
    success: true,
    error_message: null
});

print("AI Document Analyzer database initialized successfully!");
print("Collections created: logs");
print("Indexes created for optimal performance");
print("Ready to accept document analysis requests!");