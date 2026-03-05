/**
 * Emergency Override Detection
 * 
 * Detects emergency keywords in incoming messages and triggers infrastructure override
 * during off-hours to enable full functionality for urgent requests.
 * 
 * Keywords: 'urgent', 'critical', 'emergency', 'help', 'production down', 'outage', 'broken'
 */

const AWS = require('aws-sdk');

class EmergencyOverride {
    constructor() {
        this.emergencyKeywords = [
            'urgent', 'critical', 'emergency', 'help',
            'production down', 'outage', 'broken', 'down',
            'not working', 'failing', 'error', 'issue'
        ];
        
        this.lambda = new AWS.Lambda({
            region: process.env.AWS_REGION || 'us-west-2'
        });
        
        // Cache to prevent duplicate override triggers within short timespan
        this.recentOverrides = new Map();
        this.overrideCooldownMs = 10 * 60 * 1000; // 10 minutes
    }
    
    /**
     * Check if message contains emergency keywords and trigger override if needed.
     * 
     * @param {string} messageText - The incoming message text
     * @param {string} userId - User ID for logging/tracking
     * @returns {boolean} - True if emergency override was triggered
     */
    async checkForEmergencyMessage(messageText, userId = 'unknown') {
        if (!messageText || typeof messageText !== 'string') {
            return false;
        }
        
        const text = messageText.toLowerCase();
        const isEmergency = this.emergencyKeywords.some(keyword => 
            text.includes(keyword)
        );
        
        if (!isEmergency) {
            return false;
        }
        
        // Check if we're currently in off-hours
        if (!this.isOffHours()) {
            console.log(`Emergency keyword detected during business hours: "${messageText.substring(0, 50)}..."`);
            return false; // No need to override during business hours
        }
        
        // Check cooldown to prevent spam
        const lastOverride = this.recentOverrides.get(userId);
        const now = Date.now();
        
        if (lastOverride && (now - lastOverride) < this.overrideCooldownMs) {
            console.log(`Emergency override cooldown active for user ${userId}`);
            return false;
        }
        
        console.log(`EMERGENCY OVERRIDE TRIGGERED for user ${userId}: "${messageText.substring(0, 100)}..."`);
        
        try {
            await this.activateEmergencyOverride(messageText, userId);
            this.recentOverrides.set(userId, now);
            
            // Clean up old entries
            this.cleanupRecentOverrides();
            
            return true;
        } catch (error) {
            console.error(`Failed to activate emergency override: ${error.message}`);
            return false;
        }
    }
    
    /**
     * Check if current time is outside business hours.
     * Business hours: 8 AM - 6 PM, Monday-Friday (local container time)
     * 
     * @returns {boolean} - True if currently off-hours
     */
    isOffHours() {
        const now = new Date();
        const hour = now.getHours();
        const day = now.getDay(); // 0 = Sunday, 6 = Saturday
        
        // Off-hours: before 8 AM, after 6 PM, or weekends
        const isWeekend = (day === 0 || day === 6);
        const isOutsideBusinessHours = (hour < 8 || hour >= 18);
        
        return isWeekend || isOutsideBusinessHours;
    }
    
    /**
     * Invoke the working hours controller Lambda to enable emergency override.
     * 
     * @param {string} messageText - The triggering message
     * @param {string} userId - User ID who sent the message
     */
    async activateEmergencyOverride(messageText, userId) {
        const functionName = process.env.WORKING_HOURS_CONTROLLER_FUNCTION || 'openclaw-working-hours-controller';
        
        const payload = {
            action: 'emergency_override',
            triggered_by: 'message_keyword',
            duration_minutes: 120, // 2 hours default
            metadata: {
                user_id: userId,
                message_preview: messageText.substring(0, 100),
                timestamp: new Date().toISOString(),
                detected_keywords: this.emergencyKeywords.filter(keyword => 
                    messageText.toLowerCase().includes(keyword)
                )
            }
        };
        
        console.log(`Invoking emergency override: ${functionName}`);
        
        await this.lambda.invoke({
            FunctionName: functionName,
            InvocationType: 'Event', // Async invocation - don't wait for response
            Payload: JSON.stringify(payload)
        }).promise();
        
        console.log('Emergency override lambda invoked successfully');
    }
    
    /**
     * Clean up old entries from recent overrides cache.
     */
    cleanupRecentOverrides() {
        const now = Date.now();
        for (const [userId, timestamp] of this.recentOverrides.entries()) {
            if (now - timestamp > this.overrideCooldownMs) {
                this.recentOverrides.delete(userId);
            }
        }
    }
    
    /**
     * Get status of emergency override system.
     * 
     * @returns {Object} - Status information
     */
    getStatus() {
        return {
            isOffHours: this.isOffHours(),
            activeOverrides: this.recentOverrides.size,
            emergencyKeywords: this.emergencyKeywords,
            cooldownMs: this.overrideCooldownMs
        };
    }
}

module.exports = EmergencyOverride;