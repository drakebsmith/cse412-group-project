from dotenv import load_dotenv
import os
import sys
from database_interface import DatabaseInterface
from agent_tools import AgentTools
from google import genai
from google.genai import types
from rich.console import Console
from rich.markdown import Markdown

# Loads the .env variables
load_dotenv()

# Manages the agent and the entire program in general
def main():
    interface = DatabaseInterface()
    connection = interface.connect_server()
    interface.commit_schema(connection)
    interface.insert_data(connection)

    connection.set_session(readonly=True)
    tool = AgentTools(connection)

    personal_key = os.getenv("GEMINI_API_KEY")

    if not personal_key:
        print("Error: invalid or unset API key")
        sys.exit(1)

    client = genai.Client(api_key = personal_key)

    # Context for Gemini
    instructions = (
        "You are experienced in SQL and are assisting with the interfacing of a local PostgreSQL database containing Formula 1 World Championships data from 1950 to 2024."
        "When the user asks a question, retrieve the database's schema from get_database_schema(), "
        "call get_data_coverage() to verify which tables will have the information pertaining to the query, "
        "translate the question into a SQL query, and execute the query using execute_query(). "
        "Return the results in natural language to the user."
        "Refuse anything unrelated to Formula 1 and the database. Respond with a request for a relevant question."
    )
 

    # Gemini object that the user engages with
    agent = client.chats.create(
        # model = "gemini-3.8-flash", # This model seems to always be in high demand, the one below is more reliable
        model = "gemini-3.5-flash-lite",
        config = types.GenerateContentConfig(
            system_instruction = instructions, # Provides Gemini with the instructions above
            tools = [tool.get_database_schema, tool.execute_query, tool.get_data_coverage], # Informs Gemini that these functions from the AgentTools class are tools it can use
            temperature = 0.0 # Ensures that Gemini doesn't diverge from the user's prompt. The lower the value, the less divergence.
        )
    )

    print("\nWelcome to the Gemini-assisted Formula 1 World Championships (1950-2024) database server! Ask away!")
    print("\nNote: enter \"exit\" to quit the program")

    cli = Console()

    while True:
        try:
            user_input = input("\nYou > ").strip()
            if not user_input:
                print("Error: empty input, please try again")
            if user_input.lower() == "exit":
                break
            response = agent.send_message(user_input)

            print()
            cli.print(Markdown("Gemini > " + response.text))

        except Exception as user_input_error:
            print(f"Error: {user_input_error}")
            break

    interface.disconnect_server(connection)

if __name__ == "__main__":
    main()