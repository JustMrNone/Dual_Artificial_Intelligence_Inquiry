from typing import List, cast, Union, Tuple, Dict, Any
from ollama import chat 
from ollama import ChatResponse
from datetime import datetime
import json 
import os 
import sys 


SENTINEL: object = object()

class Conversation:
    def __init__(self, initiation_message: str = 'Begin Conversation', modelone: str = 'llama3.1', modeltwo: str = 'llama3.2', history_file: str = None) -> None:
        self.initiation_message: str = initiation_message

        self.modelone: str = modelone
        self.modeltwo: str = modeltwo

        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)

        history_dir: str = os.path.join(parent_dir, "History")
        os.makedirs(history_dir, exist_ok=True)

        # Use provided history_file or default to Conversations.json
        if history_file:
            self.history_file: str = history_file
        else:
            self.history_file: str = os.path.join(history_dir, "Conversations.json")
        self.history: List[str] = []
        
        # Load and store system prompts and options
        self.model_one_prompt: str = ""
        self.model_one_options: Dict[str, Any] = {}
        self.model_two_prompt: str = ""
        self.model_two_options: Dict[str, Any] = {}
        self._load_model_configs()
    
    def _load_model_configs(self) -> None:
        """Load system prompts and options for both models - from history file if available, otherwise from System_Prompts"""
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        
        # Try to load from current history file first
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                if isinstance(data, dict) and 'metadata' in data:
                    metadata = data['metadata']
                    
                    # Load Model One config from metadata
                    if 'model_one' in metadata:
                        self.model_one_prompt = metadata['model_one'].get('prompt', '')
                        self.model_one_options = metadata['model_one'].get('options', {})
                    
                    # Load Model Two config from metadata
                    if 'model_two' in metadata:
                        self.model_two_prompt = metadata['model_two'].get('prompt', '')
                        self.model_two_options = metadata['model_two'].get('options', {})
                    
                    # If we loaded configs successfully, return
                    if self.model_one_prompt or self.model_two_prompt:
                        return
            except Exception as e:
                print(f"Error loading configs from history file: {e}")
        
        # Fall back to System_Prompts if no metadata in history file
        one_path = os.path.join(parent_dir, "System_Prompts", "One", "system_prompt_one.json")
        self.model_one_prompt, self.model_one_options = self.load_prompt(one_path)
        
        two_path = os.path.join(parent_dir, "System_Prompts", "Two", "system_prompt_two.json")
        self.model_two_prompt, self.model_two_options = self.load_prompt(two_path)
    
    #LLM One
    def one(self, two_message: Union[str, object] = SENTINEL) -> ChatResponse:

        if two_message is SENTINEL:
            two_messaged: str = self.initiation_message
        else:
            two_messaged = two_message 

        system_prompt: str = self.model_one_prompt
            
        model1: ChatResponse = chat(
            model = self.modelone, 
            messages = [
            {
                'role': 'system',
                'content': system_prompt, 
            },
            {
                'role': 'user',
                'content': two_messaged,
            },
            ],
            options = {
                **self.model_one_options
            }
        )
        return model1
    
    # LLM Two
    def two(self, one_message: str) -> ChatResponse:

        system_prompt: str = self.model_two_prompt
        
        model2: ChatResponse = chat(
            model = self.modeltwo,
            messages = [
                {
                    'role': 'system',
                    'content': system_prompt
                },
                {
                    'role': 'user',
                    'content': one_message
                },
            ],
            options = {
                **self.model_two_options
            }
        )
        return model2

    #Memory
    def load_history(self) -> None:
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as history_file:
                    data = json.load(history_file)
                    
                    # Handle both old format (list) and new format (dict with metadata)
                    if isinstance(data, list):
                        # Old format - convert strings to dict format
                        self.history = []
                        for msg in data:
                            if isinstance(msg, str):
                                self.history.append({'content': msg, 'timestamp': None})
                            else:
                                self.history.append(msg)
                        print(f"Loaded {len(self.history)} messages from history (old format).")
                    elif isinstance(data, dict):
                        messages = data.get('messages', [])
                        # Convert old string messages to new format
                        self.history = []
                        for msg in messages:
                            if isinstance(msg, str):
                                self.history.append({'content': msg, 'timestamp': None})
                            else:
                                self.history.append(msg)
                        
                        # Load metadata if available
                        metadata = data.get('metadata', {})
                        if 'model_one' in metadata:
                            self.model_one_prompt = metadata['model_one'].get('prompt', self.model_one_prompt)
                            self.model_one_options = metadata['model_one'].get('options', self.model_one_options)
                        if 'model_two' in metadata:
                            self.model_two_prompt = metadata['model_two'].get('prompt', self.model_two_prompt)
                            self.model_two_options = metadata['model_two'].get('options', self.model_two_options)
                        print(f"Loaded {len(self.history)} messages from history.")
                    else:
                        self.history = []
                        print("Unknown history format. Starting fresh.")

            except (json.JSONDecodeError, IOError) as error:
                print(f"Error loading history: {error}. Starting fresh.")
                self.history = []

    def save_history(self) -> None:
        try:
            # Create data structure with metadata
            data = {
                'metadata': {
                    'model_one': {
                        'name': self.modelone,
                        'prompt': self.model_one_prompt,
                        'options': self.model_one_options,
                        'emoji': '�',
                        'display_name': 'AI One'
                    },
                    'model_two': {
                        'name': self.modeltwo,
                        'prompt': self.model_two_prompt,
                        'options': self.model_two_options,
                        'emoji': '🤖',
                        'display_name': 'AI Two'
                    },
                    'last_updated': datetime.now().isoformat() if 'datetime' in dir() else None
                },
                'messages': self.history
            }
            
            with open(self.history_file, 'w', encoding='utf-8') as history_file:
                json.dump(data, history_file, indent=2, ensure_ascii=False)
        except IOError as error:
            print(f"Error saving history: {error}")

    def save(self, content: str) -> None:
        message_data = {
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        self.history.append(message_data)
        self.save_history()    

    def load_prompt(self, filepath: str) -> Tuple[str, Dict[str, Any]]:
        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                content = file.read().strip()
                if filepath.endswith('.json'):
                    data = json.loads(content)
                    prompt_data = data.get('system_prompt', {})
                    
                    # Get text (from file or embedded)
                    text = ''
                    text_value = prompt_data.get('text', '')
                    
                    # Check if text points to a file (ends with .txt) or is the actual text
                    if text_value.endswith('.txt'):
                        text_file_path = text_value
                        if not os.path.isabs(text_file_path):
                            json_dir = os.path.dirname(filepath)
                            text_file_path = os.path.join(json_dir, text_file_path)
                        with open(text_file_path, 'r', encoding='utf-8') as txt_file:
                            text = txt_file.read().strip()
                    else:
                        text = text_value
                    
                    # Get options
                    options = prompt_data.get('options', {})
                    return text, options
                else:
                    # For .txt files, return content with default options
                    return content, {}
        except (FileNotFoundError, json.JSONDecodeError, IOError) as e:
            raise FileNotFoundError(f"Error loading '{filepath}': {e}")

    def get_model_options(self, model_name: str) -> Dict[str, Any]:
        """Get the options for a specific model (one or two)"""
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        
        if model_name.lower() == 'one':
            prompt_path = os.path.join(parent_dir, "System_Prompts", "One", "system_prompt_one.json")
        elif model_name.lower() == 'two':
            prompt_path = os.path.join(parent_dir, "System_Prompts", "Two", "system_prompt_two.json")
        else:
            raise ValueError("model_name must be 'one' or 'two'")
        
        _, options = self.load_prompt(prompt_path)
        return options

    def get_model_prompt_text(self, model_name: str) -> str:
        """Get the prompt text for a specific model (one or two)"""
        script_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(script_dir)
        
        if model_name.lower() == 'one':
            prompt_path = os.path.join(parent_dir, "System_Prompts", "One", "system_prompt_one.json")
        elif model_name.lower() == 'two':
            prompt_path = os.path.join(parent_dir, "System_Prompts", "Two", "system_prompt_two.json")
        else:
            raise ValueError("model_name must be 'one' or 'two'")
        
        text, _ = self.load_prompt(prompt_path)
        return text


def start_chat(model1: str = 'llama3.1', model2: str = 'llama3.2') -> None:

    conv: Conversation = Conversation(model1, model2)
    
    if os.path.exists(conv.history_file):
        conv.load_history()
        if conv.history:  # Resume if history has content
            last_msg = conv.history[-1]
            if last_msg.startswith("Two: "):
                current_input = last_msg.split(": ", 1)[1]
                next_speaker = "one"
            elif last_msg.startswith("One: "):
                current_input = last_msg.split(": ", 1)[1]
                next_speaker = "two"
            else:
                current_input = last_msg
                next_speaker = "one"  # Fallback
        else:
            # First run (empty history)
            conversation_initialize: ChatResponse = conv.one()
            one_init_answer: str = str(conversation_initialize.message.content or "")
            resi: str = f'One Started By: {one_init_answer}'
            conv.save(resi)
            print(resi)
            
            two_gets_one_answer: ChatResponse = conv.two(one_init_answer)
            two_answer: str = str(two_gets_one_answer.message.content or "")
            resit: str = f'Two Responded with: {two_answer}'
            conv.save(resit)
            print(resit)
            
            current_input = two_answer
            next_speaker = "one"
    else:
        # First run (no file)
        conversation_initialize: ChatResponse = conv.one()
        one_init_answer: str = str(conversation_initialize.message.content or "")
        resi: str = f'One Started By: {one_init_answer}'
        conv.save(resi)
        print(resi)
        
        two_gets_one_answer: ChatResponse = conv.two(one_init_answer)
        two_answer: str = str(two_gets_one_answer.message.content or "")
        resit: str = f'Two Responded with: {two_answer}'
        conv.save(resit)
        print(resit)
        
        current_input = two_answer
        next_speaker = "one"
    
    try:
        while True:
            if next_speaker == "one":
                one_said: str = str(conv.one(current_input).message.content or "")
                reso: str = f'One: {one_said}'
                conv.save(reso)
                print(reso)
                current_input = one_said
                next_speaker = "two"
            else:
                two_said: str = str(conv.two(current_input).message.content or "")  # Fixed: use current_input
                rest: str = f'Two: {two_said}'
                conv.save(rest)
                print(rest)
                current_input = two_said
                next_speaker = "one"
    except KeyboardInterrupt:
        print("\nConversation ended by user.")
        sys.exit(0)

if __name__ == "__main__":
    #DEBUG STATEMENTS
    # conv = Conversation()
    # print("Model One Options:", conv.get_model_options('one'))
    # print("Model Two Options:", conv.get_model_options('two'))
    # print("\n--- Model One Prompt Text ---")
    # print(conv.get_model_prompt_text('one'))
    # print("\n--- Model Two Prompt Text ---")
    # print(conv.get_model_prompt_text('two'))
    print("this is a module, run the start.py file!")



