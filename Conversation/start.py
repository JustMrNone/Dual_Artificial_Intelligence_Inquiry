from Module.eternal_discussion import start_chat 
import sys

MODEL1: str = 'llama3.1'
MODEL2: str = 'llama3.2'

def main() -> None:
    if len(sys.argv) == 3:
        MODEL1: str = sys.argv[1]
        MODEL2: str = sys.argv[2]

        print(f'Your Chosen Models: One -> {MODEL1} Two -> {MODEL2}')
        start_chat(MODEL1, MODEL2)
    if len(sys.argv) == 1:
        start_chat()
    else: 
        print("Provide exactly 2 args (or none for defaults)!")

if __name__ == "__main__":
    main()

    