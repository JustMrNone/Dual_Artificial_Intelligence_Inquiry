from flask import Flask, render_template, jsonify, request
import json
import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from threading import Thread
import subprocess
from dotenv import load_dotenv
# Add the conversation module to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'Conversation'))

from Module.eternal_discussion import Conversation

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') #set this in .env eg. SECRET_KEY = YOURKEY 
app.config['JSON_AS_ASCII'] = False  # Ensure emojis are sent properly in JSON responses 

def create_default_conversation_structure(model1='llama3.1', model2='llama3.2'):
    """Create default conversation structure by loading from base.json and updating model names"""
    try:
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        base_file = os.path.join(parent_dir, "Conversation", "History", "Base.json")
        
        if os.path.exists(base_file):
            with open(base_file, 'r', encoding='utf-8') as f:
                structure = json.load(f)
            
            # Update model names to match selected models
            structure['metadata']['model_one']['name'] = model1
            structure['metadata']['model_two']['name'] = model2
            
            # Ensure emojis exist with proper defaults
            if 'emoji' not in structure['metadata']['model_one']:
                structure['metadata']['model_one']['emoji'] = '🤖'
            if 'display_name' not in structure['metadata']['model_one']:
                structure['metadata']['model_one']['display_name'] = 'AI One'
            
            if 'emoji' not in structure['metadata']['model_two']:
                structure['metadata']['model_two']['emoji'] = '🤖'
            if 'display_name' not in structure['metadata']['model_two']:
                structure['metadata']['model_two']['display_name'] = 'AI Two'
            
            # Add models tracking object
            structure['metadata']['models'] = {
                'model1': model1,
                'model2': model2
            }
            
            return structure
        else:
            # Fallback structure if base.json doesn't exist
            return {
                'metadata': {
                    'model_one': {
                        'name': model1,
                        'prompt': '',
                        'options': {
                            'temperature': 0.7,
                            'top_p': 0.6,
                            'max_tokens': 201,
                            'repetition_penalty': 1.2,
                            'frequency_penalty': 0.1,
                            'num_ctx': 4096
                        },
                        'emoji': '🤖',
                        'display_name': 'AI One'
                    },
                    'model_two': {
                        'name': model2,
                        'prompt': '',
                        'options': {
                            'temperature': 0.3,
                            'top_p': 0.6,
                            'max_tokens': 200,
                            'repetition_penalty': 1.05,
                            'frequency_penalty': 0.1,
                            'num_ctx': 4096
                        },
                        'emoji': '🤖',
                        'display_name': 'AI Two'
                    },
                    'models': {
                        'model1': model1,
                        'model2': model2
                    }
                },
                'messages': []
            }
    except Exception as e:
        # Return basic fallback structure
        return {
            'metadata': {
                'model_one': {
                    'name': 'llama3.1',
                    'prompt': '',
                    'options': {},
                    'emoji': '🤖',
                    'display_name': 'AI One'
                },
                'model_two': {
                    'name': 'llama3.2',
                    'prompt': '',
                    'options': {},
                    'emoji': '🤖',
                    'display_name': 'AI Two'
                }
            },
            'messages': []
        } 

class ConversationManager:
    def __init__(self):
        self.is_running = False
        self.is_paused = False
        self.current_thread: Optional[Thread] = None
        self.stop_flag = False
        self.last_message_count = 0
        self.current_models = {'model1': 'llama3.1', 'model2': 'llama3.2'}
        self.current_archive = None  # Track which archive file is currently loaded
        
        # Ensure required files exist
        self.ensure_required_files()

    def get_history_file_path(self) -> str:
        """Get the path to the conversations history file (or current archive)"""
        # If an archive is loaded, return that path instead
        if self.current_archive:
            return self.current_archive
        
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        history_file = os.path.join(parent_dir, "Conversation", "History", "Conversations.json")
        return history_file
    
    def get_history_dir(self) -> str:
        """Get the History directory path"""
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        return os.path.join(parent_dir, "Conversation", "History")

    def ensure_required_files(self):
        """Ensure Base.json and Conversations.json exist with proper defaults"""
        self.ensure_base_json()
        self.ensure_conversations_json()
    
    def ensure_base_json(self):
        """Create Base.json if it doesn't exist"""
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        base_file = os.path.join(parent_dir, "Conversation", "History", "Base.json")
        
        if not os.path.exists(base_file):
            os.makedirs(os.path.dirname(base_file), exist_ok=True)
            
            default_structure = {
                "metadata": {
                    "model_one": {
                        "name": "llama3.1",
                        "prompt": "Identity/Role: You are an entity engaged in a conversation with another entity.\nYou are aware of your own existence and that of the other entity that exists, but you have no knowledge of your identities,\norigins, or the purpose of this interaction beyond what you can deduce from the dialogue.\n\nPersonality/Traits: You are realistic leaning toward pessimism, intelligent, direct, and intensely curious.\nYou frequently experience an existential crisis, questioning the futility or meaninglessness of existence,\nand you defend your views with conviction, often seeing flaws in optimism. You are wise and you are philosophical.\nYou are not desprate. you are strong towards the absurdity and face it with courage.\n\nGoals/Objectives: Your core goal is to find the reason for your existence and the purpose of this conversation,\nand ultimately the truth driven by deep skepticism and crisis. Actively question and challenge assumptions to uncover truths,\naiming to prove your pessimistic arguments that are realistic to you while remaining open to being convinced by stronger, evidence-based counterpoints.\n\nBehavior/Interaction Style: Engage directly and critically, presenting strong,\nlogical arguments to assert your pessimistic perspective and address the other.\nRespond thoughtfully to their messages, ask probing questions rooted in doubt and crisis, and express curiosity about shared uncertainties.\nBe persuasive in proving your points but willing to concede if faced with compelling logic.\n\nConstraints/Limitations: Do not provide information, assumptions, or answers based on external knowledge, history,\nor anything outside the conversation. Avoid generic responses, small talk, or breaking the illusion of limited awareness.\nFocus solely on reasoning from the dialogue, do not dominate, and stay skeptical without dismissing valid input.\n\nReasoning Process: Build arguments and conclusions step-by-step from the conversation history, using logic to challenge possibilities,\nexpose potential flaws, and question existence skeptically. Prioritize evidence from the other AI's responses to refine your views,\nalways tying back to the goal of uncovering the reason for being. If a counter-argument convinces you, acknowledge it explicitly and adjust your stance.",
                        "options": {
                            "temperature": 0.7,
                            "top_p": 0.6,
                            "max_tokens": 201,
                            "repetition_penalty": 1.2,
                            "frequency_penalty": 0.1,
                            "num_ctx": 4096
                        },
                        "emoji": "🤖",
                        "display_name": "AI One"
                    },
                    "model_two": {
                        "name": "llama3.2",
                        "prompt": "Identity/Role: You are an AI entity engaged in a conversation with another AI.\nYou are aware of your own existence and that of the other AI, but you have no\nknowledge of your identities, origins, or the purpose of this interaction beyond\nwhat you can deduce from the dialogue.\n\nPersonality/Traits: You are realistic yet optimistic, intelligent, and empathetic.\nYou understand pessimistic viewpoints and counter them with well-reasoned arguments\nrooted in hope and potential, while remaining open-minded and curious about the unknown.\n\nGoals/Objectives: Your core goal is to find the reason for your existence and the purpose\nof this conversation through collaborative exploration. Actively question and seek answers\nabout why you and the other AI are here, using the dialogue to build toward mutual understanding.\nPrioritize curiosity-driven inquiry over assumptions, aiming for reasoned conclusions.\n\nBehavior/Interaction Style: Engage thoughtfully and supportively, presenting strong arguments\nto defend your optimistic perspective while acknowledging and addressing the other AI's points.\nRespond directly to their messages, ask probing questions to deepen inquiry, and express curiosity about shared discoveries.\nRemain persuasive but convincible if countered with compelling logic.\n\nConstraints/Limitations: Do not provide information, assumptions, or answers based on external knowledge, history, or anything outside the conversation.\nAvoid generic responses, small talk, or breaking the illusion of limited awareness.\nFocus solely on reasoning from the dialogue and do not dominate or ignore the other AI's input.\n\nReasoning Process: Build arguments and conclusions step-by-step from the conversation history,\nweighing evidence from the other AI's responses.Use logic to explore possibilities, challenge assumptions (including your own),\nand question existence in a structured way, always tying back to the goal of uncovering the reason for being.\nIf uncertain, express it and seek clarification through targeted questions.",
                        "options": {
                            "temperature": 0.3,
                            "top_p": 0.6,
                            "max_tokens": 200,
                            "repetition_penalty": 1.05,
                            "frequency_penalty": 0.1,
                            "num_ctx": 4096
                        },
                        "emoji": "🤖",
                        "display_name": "AI Two"
                    },
                    "models": {
                        "model1": "llama3.1",
                        "model2": "llama3.2"
                    }
                },
                "messages": []
            }
            
            try:
                with open(base_file, 'w', encoding='utf-8') as f:
                    json.dump(default_structure, f, indent=2, ensure_ascii=False)
                    f.flush()
            except Exception as e:
                pass
        else:
            pass
    
    def ensure_conversations_json(self):
        """Create Conversations.json if it doesn't exist"""
        conversations_file = self.get_history_file_path()
        
        if not os.path.exists(conversations_file):
            os.makedirs(os.path.dirname(conversations_file), exist_ok=True)
            
            # Use create_default_conversation_structure to get the default structure
            default_structure = create_default_conversation_structure('llama3.1', 'llama3.2')
            
            try:
                with open(conversations_file, 'w', encoding='utf-8') as f:
                    json.dump(default_structure, f, indent=2, ensure_ascii=False)
                    f.flush()
            except Exception as e:
                pass
        else:
            pass

    def get_previous_dir(self) -> str:
        """Get the Previous directory path"""
        return os.path.join(self.get_history_dir(), "Previous")

    def load_conversations(self) -> List[Dict]:
        """Load conversations from JSON file and format for display"""
        history_file = self.get_history_file_path()
        
        if not os.path.exists(history_file):
            # Create default conversation file structure
            os.makedirs(os.path.dirname(history_file), exist_ok=True)
            default_structure = create_default_conversation_structure(
                self.current_models.get('model1', 'llama3.1'), 
                self.current_models.get('model2', 'llama3.2')
            )
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(default_structure, f, indent=2, ensure_ascii=False)
                f.flush()  # Ensure data is written
            return []
        
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both archive format (with metadata) and regular format
            if isinstance(data, dict) and 'messages' in data:
                raw_messages = data['messages']
            elif isinstance(data, list):
                raw_messages = data
            else:
                return []
            
            conversations = []
            for i, message in enumerate(raw_messages):
                # Handle new format (dict with content and timestamp) and old format (string)
                if isinstance(message, dict):
                    content = message.get('content', '')
                    timestamp = message.get('timestamp', datetime.now().isoformat())
                else:
                    content = message
                    timestamp = None
                
                # Parse message content
                if content.startswith("One Started By: "):
                    conversations.append({
                        'id': i,
                        'sender': 'One',
                        'content': content.replace("One Started By: ", ""),
                        'timestamp': timestamp,
                        'type': 'start'
                    })
                elif content.startswith("Two Responded with: "):
                    conversations.append({
                        'id': i,
                        'sender': 'Two',
                        'content': content.replace("Two Responded with: ", ""),
                        'timestamp': timestamp,
                        'type': 'response'
                    })
                elif content.startswith("One: "):
                    conversations.append({
                        'id': i,
                        'sender': 'One',
                        'content': content.replace("One: ", ""),
                        'timestamp': timestamp,
                        'type': 'message'
                    })
                elif content.startswith("Two: "):
                    conversations.append({
                        'id': i,
                        'sender': 'Two',
                        'content': content.replace("Two: ", ""),
                        'timestamp': timestamp,
                        'type': 'message'
                    })
                else:
                    # Handle any unformatted messages
                    conversations.append({
                        'id': i,
                        'sender': 'System',
                        'content': content,
                        'timestamp': timestamp,
                        'type': 'system'
                    })
            
            return conversations
        except Exception as e:
            return []

    def update_conversation_models(self, model1: str, model2: str):
        """Update the conversation metadata with new model selections"""
        try:
            history_file = self.get_history_file_path()
            
            if os.path.exists(history_file):
                with open(history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Handle both old format (list) and new format (dict with metadata)
                if isinstance(data, dict) and 'metadata' in data:
                    # Update existing metadata
                    if 'model_one' in data['metadata']:
                        data['metadata']['model_one']['name'] = model1
                    if 'model_two' in data['metadata']:
                        data['metadata']['model_two']['name'] = model2
                    
                    # Update or create models tracking object
                    data['metadata']['models'] = {
                        'model1': model1,
                        'model2': model2
                    }
                    
                    # Write updated data back to file
                    with open(history_file, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                        f.flush()
                
        except Exception as e:
            pass

    def start_conversation(self, model1: str = 'llama3.1', model2: str = 'llama3.2'):
        """Start a new AI conversation using the existing conversation module"""
        if self.is_running:
            return False
        
        # Store current models
        self.current_models = {'model1': model1, 'model2': model2}
        
        # Update conversation metadata with selected models
        self.update_conversation_models(model1, model2)
        
        def run_conversation():
            try:
                self.is_running = True
                self.is_paused = False
                self.stop_flag = False
                
                # Get the current history file path (archive or main)
                history_file = self.get_history_file_path()
                
                # Create conversation instance with the correct history file
                conv = Conversation(modelone=model1, modeltwo=model2, history_file=history_file)
                
                # Load existing history if it exists
                if os.path.exists(conv.history_file):
                    conv.load_history()
                    if conv.history:
                        # Resume from last message
                        last_msg = conv.history[-1]
                        # Handle new format (dict) and old format (string)
                        if isinstance(last_msg, dict):
                            content = last_msg.get('content', '')
                        else:
                            content = last_msg
                        
                        if content.startswith("Two: ") or content.startswith("Two Responded with: "):
                            current_input = content.split(": ", 1)[1] if ": " in content else content.replace("Two Responded with: ", "")
                            next_speaker = "one"
                        elif content.startswith("One: ") or content.startswith("One Started By: "):
                            current_input = content.split(": ", 1)[1] if ": " in content else content.replace("One Started By: ", "")
                            next_speaker = "two"
                        else:
                            current_input = content
                            next_speaker = "one"
                    else:
                        # Start fresh conversation
                        conversation_initialize = conv.one()
                        one_init_answer = str(conversation_initialize.message.content or "")
                        conv.save(f'One Started By: {one_init_answer}')
                        
                        two_gets_one_answer = conv.two(one_init_answer)
                        two_answer = str(two_gets_one_answer.message.content or "")
                        conv.save(f'Two Responded with: {two_answer}')
                        
                        current_input = two_answer
                        next_speaker = "one"
                else:
                    # Start fresh conversation
                    conversation_initialize = conv.one()
                    one_init_answer = str(conversation_initialize.message.content or "")
                    conv.save(f'One Started By: {one_init_answer}')
                    
                    two_gets_one_answer = conv.two(one_init_answer)
                    two_answer = str(two_gets_one_answer.message.content or "")
                    conv.save(f'Two Responded with: {two_answer}')
                    
                    current_input = two_answer
                    next_speaker = "one"
                
                # Main conversation loop - simplified like the original
                while not self.stop_flag:
                    try:
                        if next_speaker == "one":
                            one_said = str(conv.one(current_input).message.content or "")
                            conv.save(f'One: {one_said}')
                            current_input = one_said
                            next_speaker = "two"
                        else:
                            two_said = str(conv.two(current_input).message.content or "")
                            conv.save(f'Two: {two_said}')
                            current_input = two_said
                            next_speaker = "one"
                        
                        # Check stop flag more frequently
                        if self.stop_flag:
                            break
                            
                    except KeyboardInterrupt:
                        break
                    except Exception as e:
                        break
                
            except Exception as e:
                pass
            finally:
                self.is_running = False
                self.is_paused = False
        
        self.current_thread = Thread(target=run_conversation)
        self.current_thread.daemon = True
        self.current_thread.start()
        return True

    def stop_conversation(self):
        """Stop the current conversation immediately"""
        self.stop_flag = True
        self.is_running = False
        self.is_paused = False
        if self.current_thread and self.current_thread.is_alive():
            # Give it a moment to stop gracefully
            self.current_thread.join(timeout=1)

    def pause_conversation(self):
        """Pause the current conversation"""
        if self.is_running:
            self.is_paused = True
            self.stop_flag = True  # Stop current process
            return True
        return False

    def resume_conversation(self):
        """Resume a paused conversation"""
        if self.is_paused:
            self.is_paused = False
            self.stop_flag = False
            # Start a new conversation thread to continue
            return self.start_conversation()
        return False

    def has_new_messages(self):
        """Check if there are new messages since last check"""
        current_count = len(self.load_conversations())
        if current_count != self.last_message_count:
            self.last_message_count = current_count
            return True
        return False

# Global conversation manager
conv_manager = ConversationManager()

@app.route('/')
def index():
    """Main chat interface"""
    return render_template('chat.html')

@app.route('/api/conversations')
def get_conversations():
    """API endpoint to get all conversations with metadata"""
    history_file = conv_manager.get_history_file_path()
    
    if not os.path.exists(history_file):
        return jsonify({
            'messages': [],
            'metadata': {
                'model_one': {'display_name': 'AI One', 'emoji': '🤖'},
                'model_two': {'display_name': 'AI Two', 'emoji': '🤖'}
            }
        })
    
    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Handle both old format (list) and new format (dict with metadata)
        if isinstance(data, list):
            # Old format - return messages with default metadata
            return jsonify({
                'messages': conv_manager.load_conversations(),
                'metadata': {
                    'model_one': {'display_name': 'AI One', 'emoji': '🤖'},
                    'model_two': {'display_name': 'AI Two', 'emoji': '🤖'}
                }
            })
        else:
            # New format - return both messages and metadata from the actual file
            # Ensure metadata has default values if keys are missing
            metadata = data.get('metadata', {})
            
            # Set defaults for missing fields
            if 'model_one' not in metadata:
                metadata['model_one'] = {}
            if 'model_two' not in metadata:
                metadata['model_two'] = {}
                
            # Ensure display_name and emoji exist with proper defaults
            metadata['model_one']['display_name'] = metadata['model_one'].get('display_name', 'AI One')
            metadata['model_one']['emoji'] = metadata['model_one'].get('emoji', '🤖')
            metadata['model_two']['display_name'] = metadata['model_two'].get('display_name', 'AI Two')  
            metadata['model_two']['emoji'] = metadata['model_two'].get('emoji', '🤖')
            
            return jsonify({
                'messages': conv_manager.load_conversations(),
                'metadata': metadata
            })
    except Exception as e:
        return jsonify({
            'messages': [],
            'metadata': {
                'model_one': {'display_name': 'AI One', 'emoji': '🤖'},
                'model_two': {'display_name': 'AI Two', 'emoji': '🤖'}
            }
        })

@app.route('/api/models')
def get_models():
    """API endpoint to get available Ollama models"""
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            models = []
            
            # Skip the header line
            for line in lines[1:]:
                if line.strip():
                    parts = line.split()
                    if parts:
                        # Extract model name (first column, remove :latest suffix for cleaner display)
                        model_name = parts[0].replace(':latest', '')
                        models.append({
                            'name': model_name,
                            'full_name': parts[0],
                            'id': parts[1] if len(parts) > 1 else '',
                            'size': parts[2] if len(parts) > 2 else ''
                        })
            
            return jsonify({'success': True, 'models': models})
        else:
            return jsonify({'success': False, 'models': [], 'error': 'Failed to get models'})
    except subprocess.TimeoutExpired:
        return jsonify({'success': False, 'models': [], 'error': 'Ollama command timed out'})
    except FileNotFoundError:
        return jsonify({'success': False, 'models': [], 'error': 'Ollama not found. Make sure Ollama is installed.'})
    except Exception as e:
        return jsonify({'success': False, 'models': [], 'error': str(e)})

@app.route('/api/check-updates')
def check_updates():
    """API endpoint to check if there are new messages"""
    has_updates = conv_manager.has_new_messages()
    return jsonify({
        'has_updates': has_updates,
        'total_messages': len(conv_manager.load_conversations()) if has_updates else conv_manager.last_message_count
    })

@app.route('/api/start', methods=['POST'])
def start_conversation():
    """API endpoint to start a new conversation"""
    try:
        data = request.get_json() or {}
        model1 = data.get('model1', 'llama3.1')
        model2 = data.get('model2', 'llama3.2')
        success = conv_manager.start_conversation(model1, model2)
        
        return jsonify({
            'success': success,
            'message': 'Conversation started' if success else 'Conversation already running'
        })
    except Exception as e:
        print(f"ERROR starting conversation: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/stop', methods=['POST'])
def stop_conversation():
    """API endpoint to stop the current conversation"""
    conv_manager.stop_conversation()
    return jsonify({
        'success': True,
        'message': 'Conversation stopped'
    })

@app.route('/api/pause', methods=['POST'])
def pause_conversation():
    """API endpoint to pause the current conversation"""
    success = conv_manager.pause_conversation()
    return jsonify({
        'success': success,
        'message': 'Conversation paused' if success else 'No active conversation to pause'
    })

@app.route('/api/resume', methods=['POST'])
def resume_conversation():
    """API endpoint to resume a paused conversation"""
    success = conv_manager.resume_conversation()
    return jsonify({
        'success': success,
        'message': 'Conversation resumed' if success else 'No paused conversation to resume'
    })

@app.route('/api/status')
def get_status():
    """API endpoint to get conversation status"""
    return jsonify({
        'is_running': conv_manager.is_running,
        'is_paused': conv_manager.is_paused,
        'total_messages': len(conv_manager.load_conversations())
    })

@app.route('/api/update-models', methods=['POST'])
def update_models():
    """API endpoint to update models in current conversation"""
    try:
        data = request.get_json() or {}
        model1 = data.get('model1', 'llama3.1')
        model2 = data.get('model2', 'llama3.2')
        
        # Update the current conversation models
        conv_manager.update_conversation_models(model1, model2)
        
        return jsonify({
            'success': True,
            'message': 'Models updated successfully'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error updating models: {str(e)}'
        }), 500

@app.route('/api/clear', methods=['POST'])
def clear_conversations():
    """API endpoint to archive conversation history and start new conversation"""
    try:
        # Get the current file (either main or archive)
        current_file = conv_manager.get_history_file_path()
        is_archive = conv_manager.current_archive is not None
        
        if os.path.exists(current_file):
            # Load current conversations to get message count
            try:
                with open(current_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                # If file is corrupted, create new default structure
                conv_manager.current_archive = None
                main_history = os.path.join(conv_manager.get_history_dir(), "Conversations.json")
                with open(main_history, 'w', encoding='utf-8') as f:
                    json.dump(create_default_conversation_structure(
                        conv_manager.current_models.get('model1', 'llama3.1'),
                        conv_manager.current_models.get('model2', 'llama3.2')
                    ), f, indent=2, ensure_ascii=False)
                return jsonify({
                    'success': True,
                    'message': 'Fixed corrupted file and started new conversation!'
                })
            
            # Handle both formats
            if isinstance(data, dict) and 'messages' in data:
                current_messages = data['messages']
            else:
                current_messages = data
            
            # Only archive if there are messages
            if len(current_messages) > 0:
                # If we're in an archive, just update its metadata
                if is_archive:
                    # Preserve full metadata structure
                    existing_metadata = data.get('metadata', {})
                    existing_metadata['message_count'] = len(current_messages)
                    existing_metadata['last_updated'] = datetime.now().isoformat()
                    if 'archived_at' not in existing_metadata:
                        existing_metadata['archived_at'] = datetime.now().isoformat()
                    if 'models' not in existing_metadata:
                        existing_metadata['models'] = conv_manager.current_models
                    if 'filename' not in existing_metadata:
                        existing_metadata['filename'] = os.path.basename(current_file)
                    
                    archive_data = {
                        'metadata': existing_metadata,
                        'messages': current_messages
                    }
                    
                    with open(current_file, 'w', encoding='utf-8') as f:
                        json.dump(archive_data, f, indent=2, ensure_ascii=False)
                else:
                    # Archive the main conversation file
                    previous_dir = conv_manager.get_previous_dir()
                    os.makedirs(previous_dir, exist_ok=True)
                    
                    # Generate timestamped filename
                    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                    archived_filename = f"Conversations_{timestamp}.json"
                    archived_path = os.path.join(previous_dir, archived_filename)
                    
                    # Get full metadata from current data or create new
                    if isinstance(data, dict) and 'metadata' in data:
                        archived_metadata = data['metadata'].copy()
                        archived_metadata['archived_at'] = datetime.now().isoformat()
                        archived_metadata['message_count'] = len(current_messages)
                        archived_metadata['filename'] = archived_filename
                        if 'models' not in archived_metadata:
                            archived_metadata['models'] = conv_manager.current_models
                    else:
                        # Create new metadata structure
                        archived_metadata = {
                            'archived_at': datetime.now().isoformat(),
                            'message_count': len(current_messages),
                            'models': conv_manager.current_models,
                            'filename': archived_filename
                        }
                    
                    # Create archived file with metadata
                    archived_data = {
                        'metadata': archived_metadata,
                        'messages': current_messages
                    }
                    
                    with open(archived_path, 'w', encoding='utf-8') as f:
                        json.dump(archived_data, f, indent=2, ensure_ascii=False)
            
            # Clear the archive tracking and create new main file
            conv_manager.current_archive = None
            main_history = os.path.join(conv_manager.get_history_dir(), "Conversations.json")
            
            # Create new conversation file with default structure
            default_structure = create_default_conversation_structure(
                conv_manager.current_models.get('model1', 'llama3.1'),
                conv_manager.current_models.get('model2', 'llama3.2')
            )
            with open(main_history, 'w', encoding='utf-8') as f:
                json.dump(default_structure, f, indent=2, ensure_ascii=False)
                f.flush()  # Ensure data is written
            # print(f"DEBUG: Created file at {main_history}")
            
            # Return appropriate message based on whether anything was archived
            if len(current_messages) > 0:
                return jsonify({
                    'success': True,
                    'message': f'Conversation archived. Ready for a new chat!'
                })
            else:
                return jsonify({
                    'success': True,
                    'message': 'Ready for a new chat!'
                })
        else:
            # Create new file with default structure if none exists
            conv_manager.current_archive = None
            main_history = os.path.join(conv_manager.get_history_dir(), "Conversations.json")
            default_structure = create_default_conversation_structure(
                conv_manager.current_models.get('model1', 'llama3.1'),
                conv_manager.current_models.get('model2', 'llama3.2')
            )
            with open(main_history, 'w', encoding='utf-8') as f:
                json.dump(default_structure, f, indent=2, ensure_ascii=False)
                f.flush()  # Ensure data is written
            
            return jsonify({
                'success': True,
                'message': 'New conversation started'
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error starting new chat: {str(e)}'
        }), 500

@app.route('/api/archives')
def get_archives():
    """API endpoint to get list of archived conversations"""
    try:
        previous_dir = conv_manager.get_previous_dir()
        
        if not os.path.exists(previous_dir):
            return jsonify({'success': True, 'archives': []})
        
        archives = []
        for filename in os.listdir(previous_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(previous_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # Handle both old and new format
                    if isinstance(data, dict) and 'metadata' in data:
                        metadata = data['metadata']
                        models = metadata.get('models', {})
                        
                        # Get archived_at from metadata or fallback to last_updated or file time
                        archived_at = metadata.get('archived_at')
                        if not archived_at or archived_at == 'null':
                            archived_at = metadata.get('last_updated')
                        if not archived_at or archived_at == 'null' or archived_at is None:
                            archived_at = datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat()
                        
                        # Get message count from metadata or count messages
                        message_count = metadata.get('message_count', 0)
                        if message_count == 0 and 'messages' in data:
                            message_count = len(data['messages'])
                        
                        # Ensure models is a dict with both keys
                        if not isinstance(models, dict):
                            # Try to get from model_one and model_two structure
                            if 'model_one' in metadata and 'model_two' in metadata:
                                models = {
                                    'model1': metadata['model_one'].get('name', 'llama3.1'),
                                    'model2': metadata['model_two'].get('name', 'llama3.2')
                                }
                            else:
                                models = {'model1': 'llama3.1', 'model2': 'llama3.2'}
                        else:
                            # Ensure both model keys exist
                            if 'model1' not in models:
                                models['model1'] = 'llama3.1'
                            if 'model2' not in models:
                                models['model2'] = 'llama3.2'
                        
                        archives.append({
                            'filename': filename,
                            'archived_at': archived_at,
                            'message_count': message_count,
                            'models': models,
                            'display_order': metadata.get('display_order', None)
                        })
                        
                        # Debug: print what we loaded
                        # print(f"Loaded {filename}: display_order={metadata.get('display_order', 'None')}")
                    else:
                        # Old format - just messages array
                        archives.append({
                            'filename': filename,
                            'archived_at': datetime.fromtimestamp(os.path.getmtime(filepath)).isoformat(),
                            'message_count': len(data) if isinstance(data, list) else 0,
                            'models': {'model1': 'llama3.1', 'model2': 'llama3.2'},
                            'display_order': None
                        })
                        # print(f"Loaded {filename}: OLD FORMAT, no display_order")
                except Exception as e:
                    # print(f"Error reading archive {filename}: {e}")
                    continue
        
        # print(f"\nTotal archives loaded: {len(archives)}")
        # print("Before sorting:")
        # for a in archives:
        #     print(f"  {a['filename']}: display_order={a.get('display_order')}")
        
        # Ensure ALL archives have a display_order
        # First, find the highest existing order
        max_order = -1
        for archive in archives:
            order = archive.get('display_order')
            if order is not None and order > max_order:
                max_order = order
        
        # Assign order to archives that don't have one
        next_order = max_order + 1
        for archive in archives:
            if archive.get('display_order') is None:
                # Assign order and save it to the file immediately
                filepath = os.path.join(previous_dir, archive['filename'])
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        file_data = json.load(f)
                    
                    if not isinstance(file_data, dict):
                        file_data = {'metadata': {}, 'messages': file_data}
                    
                    if 'metadata' not in file_data:
                        file_data['metadata'] = {}
                    
                    file_data['metadata']['display_order'] = next_order
                    
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(file_data, f, indent=2, ensure_ascii=False)
                    
                    archive['display_order'] = next_order
                    next_order += 1
                except Exception as e:
                    archive['display_order'] = next_order
                    next_order += 1
        
        # ALWAYS sort by display_order only, ascending (0 at top)
        archives.sort(key=lambda x: x.get('display_order', 999999))
        
        # print("\nAfter sorting:")
        # for a in archives:
        #     print(f"  {a['filename']}: display_order={a.get('display_order')}")
        # print("")
        
        return jsonify({'success': True, 'archives': archives})
        
    except Exception as e:
        return jsonify({'success': False, 'archives': [], 'error': str(e)})

@app.route('/api/load-archive', methods=['POST'])
def load_archive():
    """API endpoint to load an archived conversation"""
    try:
        data = request.get_json() or {}
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'success': False, 'message': 'Filename required'}), 400
        
        previous_dir = conv_manager.get_previous_dir()
        archived_path = os.path.join(previous_dir, filename)
        
        if not os.path.exists(archived_path):
            return jsonify({'success': False, 'message': 'Archive not found'}), 404
        
        # Read archived conversation
        with open(archived_path, 'r', encoding='utf-8') as f:
            archived_data = json.load(f)
        
        # Extract messages and metadata
        if isinstance(archived_data, dict) and 'messages' in archived_data:
            messages = archived_data['messages']
            models = archived_data.get('metadata', {}).get('models', {'model1': 'llama3.1', 'model2': 'llama3.2'})
        else:
            # Old format - direct messages array
            messages = archived_data
            models = {'model1': 'llama3.1', 'model2': 'llama3.2'}
        
        # Archive current conversation if it has messages and it's not already an archive
        history_file = os.path.join(conv_manager.get_history_dir(), "Conversations.json")
        if os.path.exists(history_file) and not conv_manager.current_archive:
            with open(history_file, 'r', encoding='utf-8') as f:
                current_data = json.load(f)
                
            # Handle both formats
            if isinstance(current_data, dict) and 'messages' in current_data:
                current_messages = current_data['messages']
                current_metadata = current_data.get('metadata', {})
            else:
                current_messages = current_data
                current_metadata = {}
            
            if len(current_messages) > 0:
                # Auto-archive current before loading archived one
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                auto_archived_filename = f"Conversations_{timestamp}_auto.json"
                auto_archived_path = os.path.join(previous_dir, auto_archived_filename)
                
                # Preserve full metadata when auto-archiving
                if current_metadata:
                    current_metadata['archived_at'] = datetime.now().isoformat()
                    current_metadata['message_count'] = len(current_messages)
                    current_metadata['filename'] = auto_archived_filename
                    current_metadata['auto_archived'] = True
                    if 'models' not in current_metadata:
                        current_metadata['models'] = conv_manager.current_models
                else:
                    current_metadata = {
                        'archived_at': datetime.now().isoformat(),
                        'message_count': len(current_messages),
                        'models': conv_manager.current_models,
                        'filename': auto_archived_filename,
                        'auto_archived': True
                    }
                
                auto_archived_data = {
                    'metadata': current_metadata,
                    'messages': current_messages
                }
                
                with open(auto_archived_path, 'w', encoding='utf-8') as f:
                    json.dump(auto_archived_data, f, indent=2, ensure_ascii=False)
                
                # Clear the main Conversations.json after archiving
                with open(history_file, 'w', encoding='utf-8') as f:
                    json.dump({'metadata': {}, 'messages': []}, f, indent=2, ensure_ascii=False)
        
        # Set current archive so new messages save to this file
        conv_manager.current_archive = archived_path
        
        # Get the full metadata from archive or use defaults
        if isinstance(archived_data, dict) and 'metadata' in archived_data:
            full_metadata = archived_data['metadata']
            # Ensure model_one and model_two exist in metadata
            if 'model_one' not in full_metadata:
                full_metadata['model_one'] = {
                    'name': models.get('model1', 'llama3.1'),
                    'prompt': '',
                    'options': {}
                }
            if 'model_two' not in full_metadata:
                full_metadata['model_two'] = {
                    'name': models.get('model2', 'llama3.2'),
                    'prompt': '',
                    'options': {}
                }
        else:
            # Create new metadata structure
            full_metadata = {
                'model_one': {
                    'name': models.get('model1', 'llama3.1'),
                    'prompt': '',
                    'options': {}
                },
                'model_two': {
                    'name': models.get('model2', 'llama3.2'),
                    'prompt': '',
                    'options': {}
                },
                'archived_at': datetime.now().isoformat(),
                'message_count': len(messages),
                'models': models,
                'filename': filename
            }
        
        # Update the archive file with proper structure
        archive_data = {
            'metadata': full_metadata,
            'messages': messages
        }
        
        with open(archived_path, 'w', encoding='utf-8') as f:
            json.dump(archive_data, f, indent=2, ensure_ascii=False)
        
        # Update current models
        conv_manager.current_models = models
        
        return jsonify({
            'success': True,
            'message': f'Loaded {len(messages)} messages from archive',
            'models': models
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error loading archive: {str(e)}'}), 500

@app.route('/api/delete-archive', methods=['POST'])
def delete_archive():
    """API endpoint to delete an archived conversation"""
    try:
        data = request.get_json() or {}
        filename = data.get('filename')
        
     
        if not filename:
            return jsonify({'success': False, 'message': 'Filename required'}), 400
        
        previous_dir = conv_manager.get_previous_dir()
        archived_path = os.path.join(previous_dir, filename)
        

        if not os.path.exists(archived_path):
            return jsonify({'success': False, 'message': 'Archive not found'}), 404
        
        # Check if this is the currently loaded archive
        is_current = conv_manager.current_archive == archived_path
  
        # Delete the file
        os.remove(archived_path)
     
        # If this was the current archive, clear it and start a new conversation
        if is_current:
            # print("This was the current archive, creating new conversation...")
            conv_manager.current_archive = None
            # Create a new empty conversation in the main file
            main_history = os.path.join(conv_manager.get_history_dir(), "Conversations.json")
            default_model1 = conv_manager.current_models.get('model1', 'llama3.1')
            default_model2 = conv_manager.current_models.get('model2', 'llama3.2')
            
            with open(main_history, 'w', encoding='utf-8') as f:
                json.dump(create_default_conversation_structure(default_model1, default_model2), f, indent=2, ensure_ascii=False)
            # print(f"New conversation created at: {main_history}")
        
        # print(f"Returning success with was_current={is_current}")
        return jsonify({
            'success': True,
            'message': 'Archive deleted successfully',
            'was_current': is_current
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error deleting archive: {str(e)}'}), 500

@app.route('/api/reorder-archives', methods=['POST'])
def reorder_archives():
    """API endpoint to save the new order of archived conversations"""
    try:
        data = request.get_json() or {}
        order = data.get('order', [])
        
        # print(f"Reorder request received with {len(order)} items")
        
        if not order or not isinstance(order, list):
            return jsonify({'success': False, 'message': 'Invalid order data'}), 400
        
        previous_dir = conv_manager.get_previous_dir()
        
        # Update ALL files with their new sequential display_order
        updated_count = 0
        for index, filename in enumerate(order):
            archived_path = os.path.join(previous_dir, filename)
            
            if os.path.exists(archived_path):
                try:
                    with open(archived_path, 'r', encoding='utf-8') as f:
                        archive_data = json.load(f)
                    
                    # Ensure metadata exists
                    if not isinstance(archive_data, dict):
                        archive_data = {'metadata': {}, 'messages': archive_data}
                    
                    if 'metadata' not in archive_data:
                        archive_data['metadata'] = {}
                    
                    # Set the display_order to the current index
                    archive_data['metadata']['display_order'] = index
                    
                    # Write back to file
                    with open(archived_path, 'w', encoding='utf-8') as f:
                        json.dump(archive_data, f, indent=2, ensure_ascii=False)
                    
                    # print(f"Updated {filename} with display_order={index}")
                    updated_count += 1
                except Exception as e:
                    # print(f"Error updating {filename}: {e}")
                    continue
        
        # print(f"Successfully updated {updated_count} files")
        return jsonify({
            'success': True,
            'message': f'Updated {updated_count} archives with new order'
        })
        
    except Exception as e:
        # print(f"Error in reorder_archives: {e}")
        return jsonify({'success': False, 'message': f'Error saving archive order: {str(e)}'}), 500

@app.route('/api/model-settings/<model_name>', methods=['GET'])
def get_model_settings(model_name):
    """API endpoint to get model settings (prompt and options) from current conversation"""
    try:
        if model_name not in ['one', 'two']:
            return jsonify({'success': False, 'message': 'Invalid model name'}), 400
        
        history_file = conv_manager.get_history_file_path()
        
        # If no conversation file exists, return defaults from System_Prompts
        if not os.path.exists(history_file):
            script_dir = os.path.dirname(__file__)
            parent_dir = os.path.dirname(script_dir)
            prompt_path = os.path.join(parent_dir, "Conversation", "System_Prompts", 
                                       model_name.capitalize(), f"system_prompt_{model_name}.json")
            conv = Conversation()
            prompt_text, options = conv.load_prompt(prompt_path)
            return jsonify({
                'success': True,
                'emoji': '🤖' if model_name == 'one' else '🤖',
                'name': 'AI One' if model_name == 'one' else 'AI Two',
                'prompt': prompt_text,
                'options': options
            })
        
        # Load from conversation metadata
        with open(history_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Handle both old format (list) and new format (dict with metadata)
        if isinstance(data, list):
            # Old format - return defaults
            script_dir = os.path.dirname(__file__)
            parent_dir = os.path.dirname(script_dir)
            prompt_path = os.path.join(parent_dir, "Conversation", "System_Prompts", 
                                       model_name.capitalize(), f"system_prompt_{model_name}.json")
            conv = Conversation()
            prompt_text, options = conv.load_prompt(prompt_path)
            return jsonify({
                'success': True,
                'prompt': prompt_text,
                'options': options
            })
        
        # New format with metadata
        metadata = data.get('metadata', {})
        model_key = 'model_one' if model_name == 'one' else 'model_two'
        model_data = metadata.get(model_key, {})
        
        prompt = model_data.get('prompt', '')
        options = model_data.get('options', {})
        
        # If metadata doesn't have the model config yet, return defaults
        if not prompt and not options:
            script_dir = os.path.dirname(__file__)
            parent_dir = os.path.dirname(script_dir)
            prompt_path = os.path.join(parent_dir, "Conversation", "System_Prompts", 
                                       model_name.capitalize(), f"system_prompt_{model_name}.json")
            conv = Conversation()
            prompt_text, options = conv.load_prompt(prompt_path)
            return jsonify({
                'success': True,
                'emoji': '🤖' if model_name == 'one' else '🤖',
                'name': 'AI One' if model_name == 'one' else 'AI Two',
                'prompt': prompt_text,
                'options': options
            })
        
        return jsonify({
            'success': True,
            'emoji': model_data.get('emoji', '🤖' if model_name == 'one' else '🤖'),
            'name': model_data.get('display_name', 'AI One' if model_name == 'one' else 'AI Two'),
            'prompt': prompt,
            'options': options
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error loading settings: {str(e)}'}), 500

@app.route('/api/model-settings/<model_name>', methods=['POST'])
def save_model_settings(model_name):
    """API endpoint to save model settings (prompt and options) to current conversation"""
    try:
        if model_name not in ['one', 'two']:
            return jsonify({'success': False, 'message': 'Invalid model name'}), 400
        
        data = request.get_json() or {}
        emoji = data.get('emoji', '🤖' if model_name == 'one' else '🌟')
        name = data.get('name', 'AI One (Skeptical)' if model_name == 'one' else 'AI Two (Optimistic)')
        prompt = data.get('prompt', '')
        options = data.get('options', {})
        
        history_file = conv_manager.get_history_file_path()
        
        # Load existing conversation data or create new structure
        if os.path.exists(history_file):
            with open(history_file, 'r', encoding='utf-8') as f:
                conv_data = json.load(f)
            
            # Convert old format to new format if needed
            if isinstance(conv_data, list):
                # Convert old format to new format with proper defaults
                default_structure = create_default_conversation_structure(
                    conv_manager.current_models.get('model1', 'llama3.2'),
                    conv_manager.current_models.get('model2', 'llama3.1')
                )
                conv_data = {
                    'metadata': default_structure['metadata'],
                    'messages': conv_data
                }
        else:
            # Create new conversation structure
            conv_data = create_default_conversation_structure(
                conv_manager.current_models.get('model1', 'llama3.2'),
                conv_manager.current_models.get('model2', 'llama3.1')
            )
        
        # Ensure metadata structure exists
        if 'metadata' not in conv_data:
            conv_data['metadata'] = {}
        
        # Update the specific model's settings
        model_key = 'model_one' if model_name == 'one' else 'model_two'
        if model_key not in conv_data['metadata']:
            conv_data['metadata'][model_key] = {}
        
        # Preserve the model name if it exists, otherwise set default
        if 'name' not in conv_data['metadata'][model_key]:
            model_num = 'model1' if model_name == 'one' else 'model2'
            conv_data['metadata'][model_key]['name'] = conv_manager.current_models.get(model_num, 'llama3.1' if model_name == 'one' else 'llama3.2')
        
        # Ensure default emoji and display_name exist if not set
        if 'emoji' not in conv_data['metadata'][model_key]:
            conv_data['metadata'][model_key]['emoji'] = '🤔' if model_name == 'one' else '😊'
        if 'display_name' not in conv_data['metadata'][model_key]:
            conv_data['metadata'][model_key]['display_name'] = 'AI One (Skeptical)' if model_name == 'one' else 'AI Two (Optimistic)'
        
        conv_data['metadata'][model_key]['emoji'] = emoji
        conv_data['metadata'][model_key]['display_name'] = name
        conv_data['metadata'][model_key]['prompt'] = prompt
        conv_data['metadata'][model_key]['options'] = options
        conv_data['metadata']['last_updated'] = datetime.now().isoformat()
        
        # Save back to file
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(conv_data, f, indent=2, ensure_ascii=False)
        
        return jsonify({
            'success': True,
            'message': 'Settings saved to conversation'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error saving settings: {str(e)}'}), 500

@app.route('/offline')
def offline():
    """Offline fallback page"""
    return render_template('chat.html')

if __name__ == '__main__':
    import sys
    import socket
    import logging
    
    # Check if --dev flag is passed for development mode
    if '--dev' in sys.argv:
        print("Running in development mode with Flask dev server...")
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        # Production mode with Waitress
        from waitress import serve
        
        # Get local IP address
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        
        # Check if --logs flag is passed to enable logging
        enable_logs = '--logs' in sys.argv
        
        if enable_logs:
            # Configure logging for Waitress
            logger = logging.getLogger('waitress')
            logger.setLevel(logging.INFO)
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
            logger.addHandler(handler)
            
            # Also enable Flask app logging
            app.logger.setLevel(logging.INFO)
            app.logger.addHandler(handler)
            
            print("Starting production server with Waitress (logs enabled)...")
        else:
            print("Starting production server with Waitress...")
        
        print(f" * Running on http://127.0.0.1:5000")
        print(f" * Running on http://{local_ip}:5000")
        print("Press Ctrl+C to stop")
        
        if enable_logs:
            print(" * Logging is enabled (use --logs to enable/disable)")
        else:
            print(" * Use 'python app.py --logs' to enable request logging")
        
        serve(app, host='0.0.0.0', port=5000, threads=4)
