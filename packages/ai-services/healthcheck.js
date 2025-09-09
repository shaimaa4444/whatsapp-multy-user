/**
 * Health Check Script for AI Services
 * Used by Docker health check to verify service status
 */

const http = require('http');
const config = require('./src/config/config');

const options = {
    hostname: 'localhost',
    port: config.server.port || 3002,
    path: '/health',
    method: 'GET',
    timeout: 10000 // 10 seconds timeout for AI services
};

const healthCheck = http.request(options, (res) => {
    console.log(`AI Services health check status: ${res.statusCode}`);
    
    if (res.statusCode === 200) {
        let data = '';
        
        res.on('data', (chunk) => {
            data += chunk;
        });
        
        res.on('end', () => {
            try {
                const healthData = JSON.parse(data);
                
                // Check if all critical services are healthy
                if (healthData.status === 'healthy' && 
                    healthData.services && 
                    healthData.services.llm !== 'error' &&
                    healthData.services.rag !== 'error') {
                    console.log('All AI services are healthy');
                    process.exit(0);
                } else {
                    console.error('Some AI services are unhealthy:', healthData);
                    process.exit(1);
                }
            } catch (error) {
                console.error('Invalid health check response:', error.message);
                process.exit(1);
            }
        });
    } else {
        console.error(`Health check failed with status: ${res.statusCode}`);
        process.exit(1);
    }
});

healthCheck.on('error', (err) => {
    console.error('AI Services health check failed:', err.message);
    process.exit(1);
});

healthCheck.on('timeout', () => {
    console.error('AI Services health check timeout');
    healthCheck.destroy();
    process.exit(1);
});

healthCheck.end();