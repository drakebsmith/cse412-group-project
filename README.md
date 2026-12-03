**Clone GitHib repository:** Clone it in the directory of your choosing using the command below.
    1. *Clone repository:* git clone https://github.com/drakebsmith/cse412-group-project.git

**Set up environment:** In a terminal, navigate to the directory of the cloned repository and follow the steps below
    1. *Create virtual environment:* Execute python -m venv venv
    2. *Start virtual environment:* Execute venv\Scripts\activate.bat
    3. *Install dependencies:* Within the virtual environment, denoted by (venv) on the left of the command line, execute pip install -r dependencies.txt
    4. *Set up .env:* Copy the .env.template file in the directory as .env and reassign GEMINI_API_KEY to your API key, DB_NAME to dbf1, DB_USER to any name you want, DB_PASSWORD to any password you want, and DB_PORT to 5432.

**Set up server:** In a separate terminal, start up a local PostgreSQL server as follows
    1. *Start server:* Set PG_HOST and PG_PORT to localhost and 8888, respectively. Then, execute pg_ctl on the directory where your PostgreSQL instance is stored to start the server.
    2. *Create database and role for Gemini:* Enter the postgres database, create both the dbf1 database for the program and the agent role for Gemini, and grant the required privileges to the newly-created role (\c dbf1 can be used to quickly switch to that database).

**Run program:** In either the terminal the virtual environment was set up in or a new one brought to the directory of the cloned repository, run the program by following the below steps.
    1. *Start virtual environment:* Execute venv\Scripts\activate.bat
    2. *Execute program:* python main.py
        Note: It will take a moment for the program to import all of the .csv data from the Formula 1 dataset into the dbf1 database. On consecutive executions, the program will quickly acknowledge that the data has already been imported and display that rather than a confirmation of what was imported.

The main menu of the program should now be displayed. Here, you are given three options which are selected by entering their respective list number: begin chatting with Gemini, display the help page for further clarification on how the program works, and exit the program. As an example, enter 1 to start chatting with Gemini and ask “How many drivers were in the first Formula 1 race?”, minus the quotations. Gemini will receive your question and use the tools we created to retrieve information, such as the schema and database coverage, to craft a fitting query and execute it. Then, it will output the result of the query in natural language to you which, in this case, will be the answer of 23 drivers.
