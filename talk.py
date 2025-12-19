from ollama import chat 
from ollama import ChatResponse

SENTINEL = object()

class Conversation:
    def __init__(self, initiation_message: str = 'Begin Conversation') -> None:
        self.initiation_message = initiation_message
    
    #LLM One
    def one(self, two_message=SENTINEL) -> ChatResponse:
        
        if two_message is SENTINEL:
            input_message = self.initiation_message
        
        system_prompt: str = ''
            
        model1: ChatResponse = chat(
            model = 'llama3.1', 
            messages = [
            {
                'role': 'system',
                'content': system_prompt, 
            },
            {
                'role': 'user',
                'content': input_message,
            },
            ],
            options = {
                'temperature': 0.9 
            }
        )
        return model1
    
    # LLM Two
    def two(self, one_message: str) -> ChatResponse:
        system_prompt: str = ''
        
        model2: ChatResponse = chat(
            model = 'llama3.2',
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
                'temperature': 1.0 
            }
        )
        return model2
    
        
        
        
conversation_initialize = Conversation().one()
two_answer = Conversation().two(conversation_initialize.message.content)


print('One: ', conversation_initialize.message.content)
print('Two: ', two_answer.message.content)

# if __name__ == "__main__":
#     ...

