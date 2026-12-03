import psycopg2
import os
import sys
import time

# Class for establishing a server connection and populating the database.
class DatabaseInterface:

    # Establishes connection with local PostgreSQL server via handshake, returns connection object 
    def connect_server(self):
        try:
            connection = psycopg2.connect(
                dbname = os.getenv("DB_NAME"),
                user = os.getenv("DB_USER"),
                password = os.getenv("DB_PASSWORD"),
                host = os.getenv("DB_HOST"),
                port = os.getenv("DB_PORT")
            )  
            return connection
        
        except Exception as connection_error:
            print(f"Error: connection to PostgreSQL server could not be established due to {connection_error}")
            sys.exit(1)

    # Closes connection with local PostgreSQL server
    def disconnect_server(self, connection):
        connection.close()

    # Commits the dataset's schema to the database
    def commit_schema(self, connection):
        with connection.cursor() as cursor:
            try:
                with open("sql/updated_schema.sql", "r", encoding = "utf-8") as file:
                    script = file.read()
                cursor.execute(script)
                connection.commit()

            except Exception as cursor_error:
                print(f"Error: contents of updated_schema.sql could not be read due to {cursor_error}")
                sys.exit(1)

    # Initial load only: schema must exist and all eight target tables must be empty.
    def insert_data(self, connection):
        from import_mapping import import_csv_data

        counts = import_csv_data(connection)
        if counts:
            print(f"\nImported CSV rows: {counts}")
        time.sleep(2)
        return counts