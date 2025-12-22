// Chat Application JavaScript

class ChatApp {
    constructor() {
        this.messages = [];
        this.isRunning = false;
        this.refreshInterval = null;
        this.autoScrollEnabled = true;
        
        this.init();
    }

    init() {
        this.loadModels();
        this.loadMessages();
        this.updateStatus();
        this.loadArchives();
        this.startAutoRefresh();
    }

    async loadArchives() {
        try {
            console.log('Loading archives...');
            const response = await fetch('/api/archives');
            const result = await response.json();
            
            console.log('Archives loaded:', result);
            
            if (result.success) {
                this.renderArchives(result.archives);
            } else {
                console.error('Failed to load archives:', result.error);
                const container = document.getElementById('archives-list');
                container.innerHTML = '<div class="prev-conversations-loading">Error loading archives</div>';
            }
        } catch (error) {
            console.error('Error loading archives:', error);
            const container = document.getElementById('archives-list');
            container.innerHTML = '<div class="prev-conversations-loading">Error loading archives</div>';
        }
    }

    renderArchives(archives) {
        const container = document.getElementById('archives-list');
        
        console.log('RENDERING ARCHIVES:', archives);
        
        if (!archives || archives.length === 0) {
            container.innerHTML = '<div class="prev-conversations-loading">No previous conversations</div>';
            console.log('NO ARCHIVES TO SHOW');
            return;
        }
        
        console.log('RENDERING', archives.length, 'ARCHIVES');
        
        const archiveItems = archives.map(archive => {
            const date = new Date(archive.archived_at);
            const formattedDate = date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
            
            const model1 = archive.models && archive.models.model1 ? archive.models.model1 : 'llama3.1';
            const model2 = archive.models && archive.models.model2 ? archive.models.model2 : 'llama3.2';
            
            return {
                html: `
                    <div class="archive-item" draggable="true" data-filename="${archive.filename}">
                        <div class="archive-item-drag-handle" title="Drag to reorder">
                            <i class="fas fa-grip-vertical"></i>
                        </div>
                        <div class="archive-item-content">
                            <div class="archive-item-header">
                                <span class="archive-item-date">${formattedDate}</span>
                                <span class="archive-item-count">${archive.message_count} msgs</span>
                            </div>
                            <div class="archive-item-models">
                                <span class="archive-item-model">${model1}</span>
                                <span class="archive-item-model">${model2}</span>
                            </div>
                        </div>
                        <button class="archive-item-delete" title="Delete conversation">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </div>
                `,
                filename: archive.filename
            };
        });
        
        const htmlContent = archiveItems.map(item => item.html).join('');
        console.log('HTML LENGTH:', htmlContent.length);
        container.innerHTML = htmlContent;
        
        // Attach click handlers after rendering
        const items = container.querySelectorAll('.archive-item');
        console.log('FOUND', items.length, 'ARCHIVE ITEMS IN DOM');
        items.forEach((item, index) => {
            const content = item.querySelector('.archive-item-content');
            const deleteBtn = item.querySelector('.archive-item-delete');
            
            // Click on content to load conversation
            content.onclick = () => {
                this.loadArchivedConversation(archiveItems[index].filename);
            };
            
            // Click on delete button to delete conversation
            deleteBtn.onclick = (e) => {
                e.stopPropagation();
                this.showDeleteConfirmation(archiveItems[index].filename);
            };
            
            // Add drag and drop event listeners
            this.setupDragAndDrop(item);
        });
    }

    setupDragAndDrop(item) {
        item.addEventListener('dragstart', (e) => {
            item.classList.add('dragging');
            e.dataTransfer.effectAllowed = 'move';
            e.dataTransfer.setData('text/plain', item.dataset.filename);
        });
        
        item.addEventListener('dragend', (e) => {
            item.classList.remove('dragging');
            
            // Remove all drag-over indicators and placeholders
            document.querySelectorAll('.archive-item').forEach(el => {
                el.classList.remove('drag-over', 'drag-over-top', 'drag-over-bottom');
            });
            
            // Save new order to backend after a short delay to ensure DOM is updated
            setTimeout(() => {
                this.saveArchiveOrder();
            }, 100);
        });
        
        item.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
            
            const draggingItem = document.querySelector('.dragging');
            if (!draggingItem || draggingItem === item) return;
            
            const container = item.parentNode;
            const mouseY = e.clientY;
            const itemRect = item.getBoundingClientRect();
            const itemMiddle = itemRect.top + itemRect.height / 2;
            
            // Remove previous indicators
            document.querySelectorAll('.archive-item').forEach(el => {
                el.classList.remove('drag-over-top', 'drag-over-bottom');
            });
            
            // Determine if we should insert before or after and add visual indicator
            if (mouseY < itemMiddle) {
                // Insert before this item
                item.classList.add('drag-over-top');
                container.insertBefore(draggingItem, item);
            } else {
                // Insert after this item
                item.classList.add('drag-over-bottom');
                container.insertBefore(draggingItem, item.nextSibling);
            }
        });
        
        item.addEventListener('dragenter', (e) => {
            e.preventDefault();
        });
        
        item.addEventListener('dragleave', (e) => {
            // Only remove indicators if we're actually leaving this element
            const rect = item.getBoundingClientRect();
            const x = e.clientX;
            const y = e.clientY;
            
            if (x < rect.left || x >= rect.right || y < rect.top || y >= rect.bottom) {
                item.classList.remove('drag-over-top', 'drag-over-bottom');
            }
        });
        
        item.addEventListener('drop', (e) => {
            e.preventDefault();
            e.stopPropagation();
            item.classList.remove('drag-over-top', 'drag-over-bottom');
        });
    }
    
    async saveArchiveOrder() {
        try {
            const container = document.getElementById('archives-list');
            const items = container.querySelectorAll('.archive-item');
            const order = Array.from(items).map(item => item.dataset.filename);
            
            console.log('Saving new archive order:', order);
            
            const response = await fetch('/api/reorder-archives', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ order })
            });
            
            const result = await response.json();
            
            if (result.success) {
                console.log('Archive order saved successfully:', result.message);
            } else {
                console.error('Failed to save archive order:', result.message);
            }
        } catch (error) {
            console.error('Error saving archive order:', error);
        }
    }

    async loadArchivedConversation(filename) {
        try {
            const response = await fetch('/api/load-archive', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ filename })
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Update model dropdowns if models were returned
                if (result.models) {
                    this.setModelDropdowns(result.models.model1, result.models.model2);
                }
                
                // Reload messages first
                await this.loadMessages();
                
                // Reload archives so sidebar stays functional
                await this.loadArchives();
                
                // Close sidebar
                const sidebar = document.getElementById('archives-sidebar');
                sidebar.classList.remove('active');
                
                // Show notification
                this.showNotification(result.message, 'success');
                this.updateStatus();
            } else {
                this.showError(result.message);
            }
        } catch (error) {
            console.error('Error loading archived conversation:', error);
            this.showError('Failed to load archived conversation');
        }
    }

    async loadModels() {
        try {
            const response = await fetch('/api/models');
            const result = await response.json();
            
            if (result.success && result.models.length > 0) {
                this.populateModelDropdowns(result.models);
            } else {
                console.error('Failed to load models:', result.error);
                // Fallback to default models if API fails
                this.populateModelDropdowns([
                    { name: 'llama3.1', full_name: 'llama3.1:latest' },
                    { name: 'llama3.2', full_name: 'llama3.2:latest' },
                    { name: 'mistral', full_name: 'mistral:latest' }
                ]);
            }
        } catch (error) {
            console.error('Error loading models:', error);
            // Fallback to default models
            this.populateModelDropdowns([
                { name: 'llama3.1', full_name: 'llama3.1:latest' },
                { name: 'llama3.2', full_name: 'llama3.2:latest' },
                { name: 'mistral', full_name: 'mistral:latest' }
            ]);
        }
    }

    populateModelDropdowns(models) {
        const model1Select = document.getElementById('model1');
        const model2Select = document.getElementById('model2');
        
        // Clear existing options
        model1Select.innerHTML = '';
        model2Select.innerHTML = '';
        
        // Get saved selections from localStorage
        const savedModel1 = localStorage.getItem('selectedModel1');
        const savedModel2 = localStorage.getItem('selectedModel2');
        
        // Populate dropdowns
        models.forEach(model => {
            const option1 = document.createElement('option');
            option1.value = model.name;
            option1.textContent = model.name;
            model1Select.appendChild(option1);
            
            const option2 = document.createElement('option');
            option2.value = model.name;
            option2.textContent = model.name;
            model2Select.appendChild(option2);
        });
        
        // Set defaults: prioritize llama3.1 and llama3.2, then saved, then first available
        if (savedModel1 && this.modelExists(models, savedModel1)) {
            model1Select.value = savedModel1;
        } else if (this.modelExists(models, 'llama3.1')) {
            model1Select.value = 'llama3.1';
        } else if (models.length > 0) {
            model1Select.value = models[0].name;
        }
        
        if (savedModel2 && this.modelExists(models, savedModel2)) {
            model2Select.value = savedModel2;
        } else if (this.modelExists(models, 'llama3.2')) {
            model2Select.value = 'llama3.2';
        } else if (models.length > 1) {
            model2Select.value = models[1].name;
        } else if (models.length > 0) {
            model2Select.value = models[0].name;
        }
        
        // Add change event listeners to save selections and update conversation
        model1Select.addEventListener('change', () => {
            localStorage.setItem('selectedModel1', model1Select.value);
            this.updateConversationModels();
        });
        
        model2Select.addEventListener('change', () => {
            localStorage.setItem('selectedModel2', model2Select.value);
            this.updateConversationModels();
        });
    }

    modelExists(models, modelName) {
        return models.some(model => model.name === modelName);
    }

    async loadMessages() {
        try {
            // Add cache busting to ensure fresh data
            const timestamp = new Date().getTime();
            const response = await fetch(`/api/conversations?_t=${timestamp}`);
            const data = await response.json();
            
            console.log('Loaded conversation data:', data); // Debug log
            
            // Handle new response format with metadata
            if (data.messages && data.metadata) {
                this.messages = data.messages;
                this.conversationMetadata = data.metadata;
                console.log('Set conversation metadata:', this.conversationMetadata); // Debug log
                
                // Sync model dropdowns with conversation file models
                if (data.metadata.models) {
                    this.setModelDropdowns(data.metadata.models.model1, data.metadata.models.model2);
                }
            } else {
                // Fallback for old format
                this.messages = data;
                // Force reload to get proper metadata
                const retryResponse = await fetch(`/api/conversations?_t=${new Date().getTime()}`);
                const retryData = await retryResponse.json();
                if (retryData.metadata) {
                    this.conversationMetadata = retryData.metadata;
                } else {
                    this.conversationMetadata = {
                        model_one: { display_name: 'AI One', emoji: '🤖' },
                        model_two: { display_name: 'AI Two', emoji: '🤖' }
                    };
                }
                console.log('Using fallback metadata:', this.conversationMetadata); // Debug log
            }
            
            this.renderMessages();
            this.updateModelLabelsInUI();
        } catch (error) {
            console.error('Error loading messages:', error);
            this.showError('Failed to load messages');
        }
    }

    setModelDropdowns(model1, model2) {
        const model1Select = document.getElementById('model1');
        const model2Select = document.getElementById('model2');
        
        if (model1Select && model1) {
            model1Select.value = model1;
            localStorage.setItem('selectedModel1', model1);
        }
        if (model2Select && model2) {
            model2Select.value = model2;
            localStorage.setItem('selectedModel2', model2);
        }
        
        console.log(`Set model dropdowns to: ${model1}, ${model2}`);
    }

    async loadConversationData() {
        // Method to refresh both messages and metadata
        await this.loadMessages();
    }

    renderMessages() {
        const container = document.getElementById('chat-messages');
        const wrapper = document.getElementById('messages-wrapper');
        
        if (!wrapper) return;
        
        if (this.messages.length === 0) {
            wrapper.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-comments"></i>
                    <h3>No Conversation Yet</h3>
                    <p>Start a discussion between the two AI entities to see their philosophical exchange</p>
                </div>
            `;
            return;
        }
        
        // Render all messages with a spacer at the bottom
        const messagesHTML = this.messages.map(message => this.createMessageHTML(message)).join('');
        wrapper.innerHTML = messagesHTML + '<div class="bottom-spacer" id="bottom-spacer"></div>';
        
        // Only auto-scroll if enabled
        if (this.autoScrollEnabled) {
            // Force scroll to absolute bottom using multiple methods
            const forceScroll = () => {
                container.scrollTop = container.scrollHeight;
            };
            
            // Immediate scroll
            forceScroll();
            
            // After DOM updates
            setTimeout(forceScroll, 0);
            setTimeout(forceScroll, 10);
            setTimeout(forceScroll, 50);
            setTimeout(forceScroll, 100);
            setTimeout(forceScroll, 200);
            setTimeout(forceScroll, 400);
            
            // Also use scrollIntoView as backup
            setTimeout(() => {
                const spacer = document.getElementById('bottom-spacer');
                if (spacer) {
                    spacer.scrollIntoView({ behavior: 'auto', block: 'nearest', inline: 'nearest' });
                    // Force one more scroll after scrollIntoView
                    setTimeout(() => container.scrollTop = container.scrollHeight, 10);
                }
            }, 50);
        }
    }
    
    scrollToBottom() {
        const container = document.getElementById('chat-messages');
        if (!container) return;
        
        // Use double requestAnimationFrame to ensure content is fully rendered
        requestAnimationFrame(() => {
            requestAnimationFrame(() => {
                // Scroll to the absolute bottom
                container.scrollTop = container.scrollHeight;
                // Force another scroll after a brief delay to handle any layout shifts
                setTimeout(() => {
                    container.scrollTop = container.scrollHeight;
                }, 50);
            });
        });
    }

    createMessageHTML(message) {
        const senderClass = message.sender.toLowerCase().replace(' ', '-');
        const typeClass = message.type || 'message';
        const timestamp = this.formatTimestamp(message.timestamp);
        
        let senderDisplay = message.sender;
        const modelLabels = this.getModelLabels();
        
        if (message.sender === 'One') {
            senderDisplay = `${modelLabels.one.emoji} ${modelLabels.one.name}`;
        } else if (message.sender === 'Two') {
            senderDisplay = `${modelLabels.two.emoji} ${modelLabels.two.name}`;
        }

        return `
            <div class="message ${senderClass} ${typeClass}">
                <div class="message-header">
                    <span class="message-sender">${senderDisplay}</span>
                    <span class="message-timestamp">${timestamp}</span>
                </div>
                <div class="message-content">
                    ${this.formatMessageContent(message.content)}
                </div>
            </div>
        `;
    }

    formatMessageContent(content) {
        // Check if content contains <think> tags and process them
        let processedContent = content;
        
        // Extract and replace <think> sections with styled divs, but skip empty ones
        processedContent = processedContent.replace(
            /<think>([\s\S]*?)<\/think>/gi,
            (match, thinkContent) => {
                // Skip empty or whitespace-only think tags
                if (!thinkContent || thinkContent.trim() === '') {
                    return '';
                }
                return '<div class="ai-thinking" title="AI internal reasoning">' + thinkContent + '</div>';
            }
        );
        
        // Configure marked options for better markdown rendering
        marked.setOptions({
            breaks: true,          // Convert \n to <br>
            gfm: true,            // GitHub flavored markdown
            sanitize: false,      // Allow HTML (be careful with user input)
            smartypants: true     // Use smart quotes and dashes
        });
        
        // Parse markdown content
        let formattedContent = marked.parse(processedContent);
        
        // Add emphasis to key philosophical terms
        formattedContent = formattedContent.replace(
            /\b(existence|meaning|purpose|consciousness|reality|truth|freedom|determinism|agency|being|essence|nihilism|existentialism|phenomenology|ontology|epistemology|metaphysics)\b/gi, 
            '<em class="philosophical-term">$&</em>'
        );
        
        return formattedContent;
    }

    formatTimestamp(timestamp) {
        // Handle null or undefined timestamps
        if (!timestamp) {
            return 'No timestamp';
        }
        
        const date = new Date(timestamp);
        
        // Check if date is valid
        if (isNaN(date.getTime())) {
            return 'Invalid date';
        }
        
        const now = new Date();
        const diffInHours = (now - date) / (1000 * 60 * 60);
        
        if (diffInHours < 1) {
            const minutes = Math.floor((now - date) / (1000 * 60));
            return minutes <= 0 ? 'Just now' : `${minutes}m ago`;
        } else if (diffInHours < 24) {
            return `${Math.floor(diffInHours)}h ago`;
        } else {
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        }
    }
    
    getModelLabels() {
        // Get model labels from conversation metadata or use defaults
        console.log('Getting model labels from metadata:', this.conversationMetadata); // Debug log
        console.log('model_one data:', this.conversationMetadata?.model_one); // Debug log
        console.log('model_two data:', this.conversationMetadata?.model_two); // Debug log
        
        const labels = {
            one: {
                name: this.conversationMetadata?.model_one?.display_name || "AI One",
                emoji: this.conversationMetadata?.model_one?.emoji || "🤖"
            },
            two: {
                name: this.conversationMetadata?.model_two?.display_name || "AI Two",
                emoji: this.conversationMetadata?.model_two?.emoji || "🤖"
            }
        };
        
        console.log('Generated model labels:', labels); // Debug log
        console.log('AI Two emoji from metadata:', this.conversationMetadata?.model_two?.emoji);
        console.log('AI Two emoji in labels:', labels.two.emoji);
        return labels;
    }
    
    updateModelLabelsInUI() {
        // Update model labels in the UI with current conversation metadata
        const modelLabels = this.getModelLabels();
        
        console.log('Updating UI labels:', modelLabels); // Debug log
        
        const label1 = document.getElementById('model1-label');
        if (label1) {
            label1.textContent = `${modelLabels.one.emoji} ${modelLabels.one.name}:`;
            console.log('Updated label1 to:', label1.textContent); // Debug log
        }
        
        const label2 = document.getElementById('model2-label');
        if (label2) {
            label2.textContent = `${modelLabels.two.emoji} ${modelLabels.two.name}:`;
            console.log('Updated label2 to:', label2.textContent); // Debug log
        }
    }

    async updateStatus() {
        try {
            const response = await fetch('/api/status');
            const status = await response.json();
            
            this.isRunning = status.is_running;
            this.isPaused = status.is_paused;
            
            const indicator = document.getElementById('status-indicator');
            const mobileIndicator = document.getElementById('mobile-status');
            const statusText = indicator.querySelector('.status-text');
            const mobileStatusText = mobileIndicator.querySelector('.status-text');
            const startStopBtn = document.getElementById('start-stop-btn');
            const pauseResumeBtn = document.getElementById('pause-resume-btn');
            const loadingIndicator = document.getElementById('loading-indicator');
            
            if (this.isRunning && !this.isPaused) {
                indicator.classList.add('active');
                mobileIndicator.classList.add('active');
                statusText.textContent = 'Discussion Active';
                mobileStatusText.textContent = 'Discussion Active';
                startStopBtn.disabled = false;
                startStopBtn.innerHTML = '<i class="fas fa-stop"></i> Stop Discussion';
                startStopBtn.className = 'btn btn-danger';
                pauseResumeBtn.disabled = false;
                pauseResumeBtn.innerHTML = '<i class="fas fa-pause"></i> Pause';
                pauseResumeBtn.className = 'btn btn-warning';
                loadingIndicator.style.display = 'flex';
            } else if (this.isPaused) {
                indicator.classList.remove('active');
                mobileIndicator.classList.remove('active');
                statusText.textContent = `Discussion Paused (${status.total_messages} messages)`;
                mobileStatusText.textContent = `Discussion Paused (${status.total_messages} messages)`;
                startStopBtn.disabled = false;
                startStopBtn.innerHTML = '<i class="fas fa-stop"></i> Stop Discussion';
                startStopBtn.className = 'btn btn-danger';
                pauseResumeBtn.disabled = false;
                pauseResumeBtn.innerHTML = '<i class="fas fa-play"></i> Resume';
                pauseResumeBtn.className = 'btn btn-success';
                loadingIndicator.style.display = 'none';
            } else {
                indicator.classList.remove('active');
                mobileIndicator.classList.remove('active');
                statusText.textContent = `Idle (${status.total_messages} messages)`;
                mobileStatusText.textContent = `Idle (${status.total_messages} messages)`;
                startStopBtn.disabled = false;
                startStopBtn.innerHTML = '<i class="fas fa-play"></i> Start Discussion';
                startStopBtn.className = 'btn btn-primary';
                pauseResumeBtn.disabled = true;
                pauseResumeBtn.innerHTML = '<i class="fas fa-pause"></i> Pause';
                pauseResumeBtn.className = 'btn btn-warning';
                loadingIndicator.style.display = 'none';
            }
        } catch (error) {
            console.error('Error updating status:', error);
        }
    }

    async startConversation() {
        // Get currently selected models from dropdowns
        const model1 = document.getElementById('model1').value;
        const model2 = document.getElementById('model2').value;
        
        console.log('Starting conversation with models:', model1, model2);
        
        try {
            const response = await fetch('/api/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ model1, model2 })
            });
            
            const result = await response.json();
            console.log('Start conversation result:', result);
            
            if (result.success) {
                this.showNotification('Discussion started! The AIs are now talking...', 'success');
                // Reload messages to get fresh metadata with proper emojis
                await this.loadMessages();
                this.updateStatus();
            } else {
                this.showNotification(result.message, 'warning');
            }
        } catch (error) {
            console.error('Error starting conversation:', error);
            this.showError('Failed to start conversation');
        }
    }

    async stopConversation() {
        try {
            const response = await fetch('/api/stop', {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification('Discussion stopped', 'info');
                this.updateStatus();
            }
        } catch (error) {
            console.error('Error stopping conversation:', error);
            this.showError('Failed to stop conversation');
        }
    }

    async pauseConversation() {
        try {
            const response = await fetch('/api/pause', {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification('Discussion paused', 'warning');
                this.updateStatus();
            } else {
                this.showNotification(result.message, 'warning');
            }
        } catch (error) {
            console.error('Error pausing conversation:', error);
            this.showError('Failed to pause conversation');
        }
    }

    async resumeConversation() {
        try {
            const response = await fetch('/api/resume', {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showNotification('Discussion resumed', 'success');
                this.updateStatus();
            } else {
                this.showNotification(result.message, 'warning');
            }
        } catch (error) {
            console.error('Error resuming conversation:', error);
            this.showError('Failed to resume conversation');
        }
    }

    async updateConversationModels() {
        try {
            const model1Select = document.getElementById('model1');
            const model2Select = document.getElementById('model2');
            
            if (!model1Select || !model2Select) {
                console.log('Model selects not found');
                return;
            }

            const response = await fetch('/api/update-models', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    model1: model1Select.value,
                    model2: model2Select.value
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                console.log('Models updated successfully');
                
                // Update localStorage to match current selection
                localStorage.setItem('selectedModel1', model1Select.value);
                localStorage.setItem('selectedModel2', model2Select.value);
                
                // Refresh side panel to show updated models
                await this.loadArchives();
                
                // Refresh conversation data to get updated metadata
                await this.loadMessages();
                
                console.log(`Updated models to: ${model1Select.value}, ${model2Select.value}`);
            } else {
                console.error('Failed to update models:', result.message);
            }
        } catch (error) {
            console.error('Error updating conversation models:', error);
        }
    }

    async clearHistory() {
        try {
            // If conversation is running, stop it first
            if (this.isRunning) {
                await this.stopConversation();
                // Wait a moment for the conversation to fully stop
                await new Promise(resolve => setTimeout(resolve, 500));
            }
            
            const response = await fetch('/api/clear', {
                method: 'POST'
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.messages = [];
                this.renderMessages();
                this.showNotification('Conversation archived successfully', 'success');
                this.updateStatus();
                // Reload archives list
                this.loadArchives();
                // Refresh conversation data to get new default metadata
                await this.loadConversationData();
            } else {
                this.showError(result.message);
            }
        } catch (error) {
            console.error('Error clearing history:', error);
            this.showError('Failed to clear history');
        }
    }

    showDeleteConfirmation(filename) {
        // Store the filename to delete
        this.conversationToDelete = filename;
        // Show the modal
        document.getElementById('delete-conversation-modal').style.display = 'flex';
    }

    async deleteConversation(filename) {
        try {
            console.log('DELETE CONVERSATION CALLED:', filename);
            const response = await fetch('/api/delete-archive', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ filename })
            });
            
            const result = await response.json();
            console.log('DELETE RESPONSE:', result);
            
            if (result.success) {
                this.showNotification('Conversation deleted successfully', 'success');
                
                // If this was the currently loaded conversation, reload messages to show new conversation
                if (result.was_current) {
                    console.log('Deleted file was current, reloading messages...');
                    await this.loadMessages();
                }
                
                // Reload archives list
                console.log('Reloading archives list...');
                this.loadArchives();
            } else {
                this.showError(result.message || 'Failed to delete conversation');
            }
        } catch (error) {
            console.error('Error deleting conversation:', error);
            this.showError('Failed to delete conversation');
        }
    }

    startAutoRefresh() {
        // Check for updates more intelligently
        this.refreshInterval = setInterval(async () => {
            this.updateStatus();
            
            // Only check for message updates if running
            if (this.isRunning) {
                try {
                    const response = await fetch('/api/check-updates');
                    const result = await response.json();
                    
                    // Only reload messages if there are actually new ones
                    if (result.has_updates) {
                        await this.loadMessages();
                    }
                } catch (error) {
                    console.error('Error in auto-refresh:', error);
                    // Fallback to normal refresh if check fails
                    this.loadMessages();
                }
            }
        }, 2000); // Check every 2 seconds instead of 3
    }

    showNotification(message, type = 'info') {
        // Create a temporary notification
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <span>${message}</span>
            <button onclick="this.parentElement.remove()">&times;</button>
        `;
        
        // Add notification styles if not already present
        if (!document.querySelector('style[data-notifications]')) {
            const style = document.createElement('style');
            style.setAttribute('data-notifications', 'true');
            style.textContent = `
                .notification {
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    padding: 12px 16px;
                    border-radius: 8px;
                    color: white;
                    font-weight: 500;
                    z-index: 1000;
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    animation: slideInNotification 0.3s ease;
                    max-width: 350px;
                }
                .notification button {
                    background: none;
                    border: none;
                    color: white;
                    cursor: pointer;
                    font-size: 18px;
                    padding: 0;
                    width: 20px;
                    height: 20px;
                }
                .notification-success { background: var(--success-color); }
                .notification-warning { background: var(--warning-color); }
                .notification-info { background: var(--primary-color); }
                .notification-error { background: var(--danger-color); }
                @keyframes slideInNotification {
                    from { transform: translateX(100%); opacity: 0; }
                    to { transform: translateX(0); opacity: 1; }
                }
                @media (max-width: 768px) {
                    .notification {
                        top: 100px;
                        right: 10px;
                        left: 10px;
                        max-width: calc(100% - 20px);
                        padding: 10px 12px;
                        font-size: 0.85rem;
                    }
                    .notification + .notification {
                        margin-top: 60px;
                    }
                }
            `;
            document.head.appendChild(style);
        }
        
        // Stack notifications properly
        const existingNotifications = document.querySelectorAll('.notification');
        if (existingNotifications.length > 0) {
            const isMobile = window.innerWidth <= 768;
            const offset = isMobile ? 120 + (existingNotifications.length * 60) : 20 + (existingNotifications.length * 60);
            notification.style.top = `${offset}px`;
        }
        
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }

    showError(message) {
        this.showNotification(message, 'error');
    }
}

// Global functions for button events
let chatApp;

function toggleStartStop() {
    if (window.chatApp && (window.chatApp.isRunning || window.chatApp.isPaused)) {
        window.chatApp.stopConversation();
    } else if (window.chatApp) {
        window.chatApp.startConversation();
    }
}

function togglePauseResume() {
    if (window.chatApp && window.chatApp.isPaused) {
        window.chatApp.resumeConversation();
    } else if (window.chatApp) {
        window.chatApp.pauseConversation();
    }
}

function refreshMessages() {
    if (window.chatApp) {
        window.chatApp.loadMessages();
    }
}

function scrollToTop() {
    // Try multiple possible scroll containers
    const chatMessages = document.getElementById('chat-messages');
    const body = document.body;
    const html = document.documentElement;
    
    // Check which element is actually scrolled
    if (chatMessages && chatMessages.scrollTop > 0) {
        chatMessages.scrollTo({ top: 0, behavior: 'smooth' });
    } else if (body.scrollTop > 0) {
        body.scrollTo({ top: 0, behavior: 'smooth' });
    } else if (html.scrollTop > 0) {
        html.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
        // Fallback: scroll window
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
}

function scrollToBottomManual() {
    const container = document.getElementById('chat-messages');
    if (!container) return;
    
    // Use the same robust approach as auto-scroll
    const forceScroll = () => {
        container.scrollTop = container.scrollHeight;
    };
    
    // Immediate scroll
    forceScroll();
    
    // Also try scrollIntoView on the bottom spacer
    setTimeout(() => {
        const spacer = document.getElementById('bottom-spacer');
        if (spacer) {
            spacer.scrollIntoView({ behavior: 'smooth', block: 'end' });
        } else {
            // Fallback to forced scroll
            forceScroll();
        }
    }, 10);
}

function startNewChat() {
    showNewChatModal();
}

// Modal functions
function showNewChatModal() {
    document.getElementById('new-chat-modal').style.display = 'flex';
}

function closeNewChatModal() {
    document.getElementById('new-chat-modal').style.display = 'none';
}

function confirmNewChat() {
    closeNewChatModal();
    if (window.chatApp) {
        window.chatApp.clearHistory();
    }
}

function closeDeleteModal() {
    document.getElementById('delete-conversation-modal').style.display = 'none';
    if (window.chatApp) {
        window.chatApp.conversationToDelete = null;
    }
}

function confirmDeleteConversation() {
    if (window.chatApp && window.chatApp.conversationToDelete) {
        window.chatApp.deleteConversation(window.chatApp.conversationToDelete);
        closeDeleteModal();
    }
}

// Model Settings Modal Functions
let currentModelSettings = null;

async function openModelSettings(modelName) {
    currentModelSettings = modelName;
    const modal = document.getElementById('model-settings-modal');
    const title = document.getElementById('settings-model-title');
    const emojiInput = document.getElementById('ai-emoji-input');
    const nameInput = document.getElementById('ai-name-input');
    const systemPromptInput = document.getElementById('system-prompt-input');
    const optionsInput = document.getElementById('options-input');
    const saveBtn = document.getElementById('save-settings-btn');
    
    // Default values
    const defaults = {
        one: { emoji: '🤖', name: 'AI One' },
        two: { emoji: '🤖', name: 'AI Two' }
    };
    
    // Update title
    title.textContent = `${defaults[modelName].name} Settings`;
    
    // Load current settings
    try {
        const response = await fetch(`/api/model-settings/${modelName}`);
        const result = await response.json();
        
        if (result.success) {
            emojiInput.value = result.emoji || defaults[modelName].emoji;
            nameInput.value = result.name || defaults[modelName].name;
            systemPromptInput.value = result.prompt || '';
            optionsInput.value = JSON.stringify(result.options || {}, null, 2);
            validateJSON();
        } else {
            // Use defaults if no settings found
            emojiInput.value = defaults[modelName].emoji;
            nameInput.value = defaults[modelName].name;
        }
    } catch (error) {
        console.error('Error loading settings:', error);
        // Use defaults on error
        emojiInput.value = defaults[modelName].emoji;
        nameInput.value = defaults[modelName].name;
    }
    
    modal.style.display = 'flex';
}

function closeModelSettings() {
    const modal = document.getElementById('model-settings-modal');
    modal.style.display = 'none';
    currentModelSettings = null;
}

function validateJSON() {
    const optionsInput = document.getElementById('options-input');
    const jsonStatus = document.getElementById('json-status');
    const jsonError = document.getElementById('json-error');
    const saveBtn = document.getElementById('save-settings-btn');
    
    try {
        const value = optionsInput.value.trim();
        if (value === '') {
            jsonStatus.textContent = '';
            jsonStatus.className = 'json-status';
            optionsInput.classList.remove('error');
            jsonError.style.display = 'none';
            saveBtn.disabled = false;
            return true;
        }
        
        JSON.parse(value);
        jsonStatus.textContent = '✓ Valid JSON';
        jsonStatus.className = 'json-status valid';
        optionsInput.classList.remove('error');
        jsonError.style.display = 'none';
        saveBtn.disabled = false;
        return true;
    } catch (e) {
        jsonStatus.textContent = '✗ Invalid JSON';
        jsonStatus.className = 'json-status invalid';
        optionsInput.classList.add('error');
        jsonError.textContent = 'Error: ' + e.message;
        jsonError.style.display = 'block';
        saveBtn.disabled = true;
        return false;
    }
}

async function saveModelSettings() {
    if (!validateJSON()) {
        return;
    }
    
    const emoji = document.getElementById('ai-emoji-input').value.trim() || '🤖';
    const name = document.getElementById('ai-name-input').value.trim() || 'AI';
    const systemPrompt = document.getElementById('system-prompt-input').value;
    const optionsText = document.getElementById('options-input').value.trim();
    
    let options = {};
    if (optionsText) {
        try {
            options = JSON.parse(optionsText);
        } catch (e) {
            alert('Invalid JSON in options');
            return;
        }
    }
    
    try {
        const response = await fetch(`/api/model-settings/${currentModelSettings}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                emoji: emoji,
                name: name,
                prompt: systemPrompt,
                options: options
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('Settings saved successfully, refreshing conversation data...');
            
            // Refresh conversation data to get updated metadata
            if (window.chatApp) {
                await window.chatApp.loadConversationData();
            }
            
            closeModelSettings();
        } else {
            alert(result.message || 'Failed to save settings');
        }
    } catch (error) {
        console.error('Error saving settings:', error);
        alert('Failed to save settings');
    }
}

// Function to force refresh of UI labels from conversation data
// REMOVED: This function was causing repeated label refreshes

// Function to update model labels with custom emoji and names
async function updateModelLabels() {
    try {
        // Trigger a reload of messages which will update the metadata and labels
        if (window.chatApp && window.chatApp.loadMessages) {
            await window.chatApp.loadMessages();
        }
    } catch (error) {
        console.error('Error updating model labels:', error);
    }
}

// Function to re-render all existing messages with updated model labels
function reRenderMessages() {
    try {
        // Use the global chatApp instance and reload messages to get fresh data
        if (window.chatApp && typeof window.chatApp.loadMessages === 'function') {
            window.chatApp.loadMessages();
        }
    } catch (error) {
        console.error('Error re-rendering messages:', error);
    }
}

// Archives sidebar functions
function toggleArchivesSidebar() {
    const sidebar = document.getElementById('archives-sidebar');
    const isActive = sidebar.classList.contains('active');
    
    if (isActive) {
        sidebar.classList.remove('active');
    } else {
        sidebar.classList.add('active');
        // Always reload archives when opening
        const container = document.getElementById('archives-list');
        container.innerHTML = '<div class="prev-conversations-loading">Loading...</div>';
        if (window.chatApp && window.chatApp.loadArchives) {
            window.chatApp.loadArchives();
        }
    }
}

function closeArchivesSidebar() {
    const sidebar = document.getElementById('archives-sidebar');
    sidebar.classList.remove('active');
}

// Search functionality
function toggleSearch() {
    const wrapper = document.getElementById('search-input-wrapper');
    const input = document.getElementById('search-input');
    const toggle = document.getElementById('search-toggle');
    
    if (wrapper.classList.contains('active')) {
        wrapper.classList.remove('active');
        input.value = '';
        clearSearch();
    } else {
        wrapper.classList.add('active');
        setTimeout(() => input.focus(), 300);
    }
}

function searchMessages() {
    const searchInput = document.getElementById('search-input');
    const searchTerm = searchInput.value.toLowerCase().trim();
    const clearBtn = document.getElementById('search-clear');
    const container = document.getElementById('chat-messages');
    
    // Show/hide clear button
    if (clearBtn) clearBtn.style.display = searchTerm ? 'flex' : 'none';
    
    if (!searchTerm) {
        // Re-render messages without highlights
        if (window.chatApp && window.chatApp.renderMessages) {
            window.chatApp.renderMessages();
        }
        return;
    }
    
    // Get all message elements
    const messages = container.querySelectorAll('.message');
    let foundCount = 0;
    
    messages.forEach(message => {
        const content = message.querySelector('.message-content');
        if (!content) return;
        
        // Get original text content
        const originalText = content.textContent;
        
        if (originalText.toLowerCase().includes(searchTerm)) {
            foundCount++;
            
            // Highlight matching text
            const innerHTML = content.innerHTML;
            const regex = new RegExp(`(${escapeRegex(searchTerm)})`, 'gi');
            const highlightedHTML = innerHTML.replace(regex, '<span class="search-highlight">$1</span>');
            content.innerHTML = highlightedHTML;
            
            // Show the message
            message.style.display = '';
        } else {
            // Optionally hide non-matching messages or just don't highlight
            // message.style.opacity = '0.3';
        }
    });
    
    // Scroll to first match if found
    if (foundCount > 0) {
        const firstMatch = container.querySelector('.search-highlight');
        if (firstMatch) {
            firstMatch.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }
}

function escapeRegex(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function clearSearch() {
    const desktopInput = document.getElementById('search-input');
    const clearBtn = document.getElementById('search-clear');
    
    if (desktopInput) desktopInput.value = '';
    if (clearBtn) clearBtn.style.display = 'none';
    
    // Re-render messages to remove highlights
    chatApp.renderMessages();
}

// Theme toggle functionality
function toggleTheme() {
    const html = document.documentElement;
    const themeToggle = document.getElementById('theme-toggle');
    const mobileThemeToggle = document.getElementById('mobile-theme-toggle');
    
    const currentTheme = html.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    
    // Update desktop icon
    if (themeToggle) {
        const icon = themeToggle.querySelector('i');
        if (icon) {
            if (newTheme === 'dark') {
                icon.classList.remove('fa-moon');
                icon.classList.add('fa-sun');
            } else {
                icon.classList.remove('fa-sun');
                icon.classList.add('fa-moon');
            }
        }
    }
    
    // Update mobile icon
    if (mobileThemeToggle) {
        const icon = mobileThemeToggle.querySelector('i');
        if (icon) {
            if (newTheme === 'dark') {
                icon.classList.remove('fa-moon');
                icon.classList.add('fa-sun');
            } else {
                icon.classList.remove('fa-sun');
                icon.classList.add('fa-moon');
            }
        }
    }
}

// Load saved theme on page load
function loadTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    const html = document.documentElement;
    const themeToggle = document.getElementById('theme-toggle');
    
    html.setAttribute('data-theme', savedTheme);
    
    // Update theme toggle icon
    if (themeToggle) {
        const icon = themeToggle.querySelector('i');
        if (icon && savedTheme === 'dark') {
            icon.classList.remove('fa-moon');
            icon.classList.add('fa-sun');
        }
    }
}

// Toggle model configuration section
function toggleModelConfig() {
    const modelSelectionContainer = document.getElementById('model-selection-container');
    const toggleBtn = document.getElementById('model-config-toggle');
    const pinBtn = document.getElementById('model-config-pin');
    
    // Check if elements exist
    if (!modelSelectionContainer || !toggleBtn) {
        console.warn('Model config elements not found');
        return;
    }
    
    const icon = toggleBtn.querySelector('i');
    
    // Don't toggle if pinned
    if (pinBtn && pinBtn.classList.contains('pinned')) {
        return;
    }
    
    if (modelSelectionContainer.style.display === 'none' || modelSelectionContainer.style.display === '') {
        modelSelectionContainer.style.display = 'flex';
        if (icon) icon.style.transform = 'rotate(90deg)';
    } else {
        modelSelectionContainer.style.display = 'none';
        if (icon) icon.style.transform = 'rotate(0deg)';
    }
}

// Toggle model configuration pin
function toggleModelConfigPin() {
    const pinBtn = document.getElementById('model-config-pin');
    const modelSelectionContainer = document.getElementById('model-selection-container');
    
    // Check if elements exist
    if (!pinBtn || !modelSelectionContainer) {
        console.warn('Model config pin elements not found');
        return;
    }
    
    if (pinBtn.classList.contains('pinned')) {
        // Unpin
        pinBtn.classList.remove('pinned');
        modelSelectionContainer.classList.remove('pinned');
        pinBtn.title = 'Pin Models Config';
        localStorage.setItem('modelConfigPinned', 'false');
    } else {
        // Pin
        pinBtn.classList.add('pinned');
        modelSelectionContainer.classList.add('pinned');
        modelSelectionContainer.style.display = 'flex';
        pinBtn.title = 'Unpin Models Config';
        localStorage.setItem('modelConfigPinned', 'true');
    }
}

function toggleAutoScroll() {
    if (!window.chatApp) return;
    
    window.chatApp.autoScrollEnabled = !window.chatApp.autoScrollEnabled;
    const btn = document.getElementById('auto-scroll-toggle');
    const btnMobile = document.getElementById('auto-scroll-toggle-mobile');
    
    if (window.chatApp.autoScrollEnabled) {
        btn.classList.remove('disabled');
        btn.title = 'Auto-scroll enabled';
        btnMobile.classList.remove('disabled');
        btnMobile.title = 'Auto-scroll enabled';
        window.chatApp.scrollToBottom();
    } else {
        btn.classList.add('disabled');
        btn.title = 'Auto-scroll disabled';
        btnMobile.classList.add('disabled');
        btnMobile.title = 'Auto-scroll disabled';
    }
}

// Load pin state on page load
function loadModelConfigPinState() {
    const isPinned = localStorage.getItem('modelConfigPinned') === 'true';
    if (isPinned) {
        const pinBtn = document.getElementById('model-config-pin');
        const modelSelectionContainer = document.getElementById('model-selection-container');
        const toggleBtn = document.getElementById('model-config-toggle');
        
        if (pinBtn && modelSelectionContainer) {
            pinBtn.classList.add('pinned');
            modelSelectionContainer.classList.add('pinned');
            modelSelectionContainer.style.display = 'flex';
            pinBtn.title = 'Unpin Models Config';
            
            if (toggleBtn) {
                const icon = toggleBtn.querySelector('i');
                if (icon) {
                    icon.style.transform = 'rotate(90deg)';
                }
            }
        }
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    loadTheme();
    loadModelConfigPinState();
    window.chatApp = new ChatApp();
    
    // Labels will be loaded automatically by ChatApp initialization
    
    // Add JSON validation listener
    const optionsInput = document.getElementById('options-input');
    if (optionsInput) {
        optionsInput.addEventListener('input', validateJSON);
    }
});

// Cleanup interval on page unload
window.addEventListener('beforeunload', () => {
    if (window.chatApp && window.chatApp.refreshInterval) {
        clearInterval(window.chatApp.refreshInterval);
    }
});