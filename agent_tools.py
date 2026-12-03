import json
from typing import List, Optional, Dict

# Class for our proprietary tools for Gemini.
class AgentTools:

    def __init__(self, connection):
        # Instance variable for the connection object so Gemini can utilize the
        # tools seamlessly. 
        self.connection = connection

        # Describes how to reach `year` for each table (None = no year dimension),
        # and which fields are worth checking for NULLs.
        self.TABLE_META = {
            "races":        {"from": "races r", "year_expr": "r.year",
                            "nullable_fields": ["r.time"]},
            "results":      {"from": "results res JOIN races r ON res.raceid = r.raceid",
                            "year_expr": "r.year",
                            "nullable_fields": ["res.time", "res.fastestlaptime", "res.fastestlapspeed"]},
            "pit_stops":    {"from": "pit_stops ps JOIN results res ON ps.resultid = res.resultid "
                                    "JOIN races r ON res.raceid = r.raceid",
                            "year_expr": "r.year",
                            "nullable_fields": ["ps.time", "ps.duration"]},
            "lap_times":    {"from": "lap_times lt JOIN results res ON lt.resultid = res.resultid "
                                    "JOIN races r ON res.raceid = r.raceid",
                            "year_expr": "r.year",
                            "nullable_fields": ["lt.position"]},
            "circuits":     {"from": "circuits", "year_expr": None, "nullable_fields": ["location", "country"]},
            "drivers":      {"from": "drivers", "year_expr": None, "nullable_fields": ["code", "dob", "nationality"]},
            "constructors": {"from": "constructors", "year_expr": None, "nullable_fields": ["nationality"]},
            "statuses":     {"from": "statuses", "year_expr": None, "nullable_fields": []},
        }
        # Human-readable descriptions of each field, for schema documentation purposes.
        self.field_descriptions = {
            # Circuits
            "circuits.circuitid": "Id",
            "circuits.circuitref": "Reference name of circuit",
            "circuits.name": "Actual name of circuit",
            "circuits.location": "City",
            "circuits.country": "Country",

            # Drivers
            "drivers.driverid": "Id",
            "drivers.driverref": "Reference name of driver",
            "drivers.number": "Driver number",
            "drivers.code": "3-letter alphabet code of driver",
            "drivers.forename": "First name",
            "drivers.surname": "Last name",
            "drivers.dob": "Date of birth",
            "drivers.nationality": "Country",

            # Constructors
            "constructors.constructorid": "Id",
            "constructors.constructorref": "Reference name of constructor",
            "constructors.name": "Actual name of constructor",
            "constructors.nationality": "Country",

            # Statuses
            "statuses.statusid": "Id",
            "statuses.status": "Name",

            # Races
            "races.raceid": "Id of race",
            "races.year": "Year",
            "races.round": "Race number",
            "races.circuitid": "Id of circuit",
            "races.name": "Name of race",
            "races.date": "Date",
            "races.time": "Time",

            # Results
            "results.resultid": "Id",
            "results.raceid": "Id of race",
            "results.driverid": "Id of driver",
            "results.constructorid": "Id of constructor",
            "results.statusid": "Id of result status",
            "results.number": "Car number",
            "results.grid": "Position in starting grid",
            "results.positionorder": "Final rank",
            "results.points": "Points",
            "results.laps": "Number of laps completed",
            "results.time": "Total elapsed race time",
            "results.fastestlaptime": "Fastest lap time recorded by the driver",
            "results.fastestlapspeed": "Speed recorded during the driver's fastest lap",

            # Pit Stops
            "pit_stops.resultid": "Id of the corresponding race result",
            "pit_stops.stop": "Stop number",
            "pit_stops.lap": "Lap number",
            "pit_stops.time": "Time of pit stop",
            "pit_stops.duration": "Duration of pit stop",

            # Lap Times
            "lap_times.resultid": "Id of the corresponding race result",
            "lap_times.lap": "Lap number",
            "lap_times.position": "Driver position on that lap",
            "lap_times.time": "Time"
        }

    def get_database_schema(self) -> str:

        try:

            with self.connection.cursor() as cursor:

                # Get columns and datatypes
                cursor.execute("""
                    SELECT table_name, column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                    ORDER BY table_name, ordinal_position;
                """)
                columns = cursor.fetchall()

                # Get primary keys
                cursor.execute("""
                    SELECT
                        c.relname,
                        a.attname
                    FROM pg_constraint p
                    JOIN pg_class c
                        ON c.oid = p.conrelid
                    JOIN pg_namespace n
                        ON n.oid = c.relnamespace
                    JOIN unnest(p.conkey) AS k(attnum)
                        ON TRUE
                    JOIN pg_attribute a
                        ON a.attrelid = c.oid
                        AND a.attnum = k.attnum
                    WHERE p.contype = 'p'
                        AND n.nspname = 'public';
                """)
                primary_keys = set(cursor.fetchall())

                # Get foreign keys
                cursor.execute("""
                    SELECT
                        source.relname,
                        source_col.attname,
                        target.relname,
                        target_col.attname
                    FROM pg_constraint p
                    JOIN pg_class source
                        ON source.oid = p.conrelid
                    JOIN pg_class target
                        ON target.oid = p.confrelid
                    JOIN pg_namespace n
                        ON n.oid = source.relnamespace
                    JOIN unnest(p.conkey) WITH ORDINALITY
                        AS source_key(attnum, pos)
                        ON TRUE
                    JOIN unnest(p.confkey) WITH ORDINALITY
                        AS target_key(attnum, pos)
                        ON source_key.pos = target_key.pos
                    JOIN pg_attribute source_col
                        ON source_col.attrelid = source.oid
                        AND source_col.attnum = source_key.attnum
                    JOIN pg_attribute target_col
                        ON target_col.attrelid = target.oid
                        AND target_col.attnum = target_key.attnum
                    WHERE p.contype = 'f'
                        AND n.nspname = 'public';
                """)
                foreign_keys = {
                    (table, column): (foreign_table, foreign_column)
                    for table, column, foreign_table, foreign_column
                    in cursor.fetchall()
                }

        
                if not columns:
                    return "No matching tables were found"
                
                # Builds the formatted schema description that will be sent to Gemini
                schema_info = []
                current_table = None

                # Adds table and column information to the schema_info list, including primary and foreign key annotations
                for table_name, column_name, data_type in columns:
                    if table_name != current_table:
                        schema_info.append(f"\nTable: {table_name}")
                        current_table = table_name

                    column_info = f"  - {column_name} ({data_type})"

                    if (table_name, column_name) in primary_keys:
                        column_info += " [PRIMARY KEY]"

                    if (table_name, column_name) in foreign_keys:
                        foreign_table, foreign_column = foreign_keys[
                            (table_name, column_name)
                        ]

                        column_info += (
                            f" [FOREIGN KEY -> "
                            f"{foreign_table}({foreign_column})]"
                        )

                    description = self.field_descriptions.get(
                        f"{table_name}.{column_name}"
                    )

                    if description:
                        column_info += f" | Description: {description}"

                    schema_info.append(column_info)

                return "\n".join(schema_info)

        except Exception as schema_error:
            self.connection.rollback()
            return f"Error reading schema: {str(schema_error)}"

    def execute_query(self, sql_query: str):
        # Function that Gemini will call to execute a user's natural language query as a SQL query
        try:
            query = sql_query.strip().lower()
            # Prevents Gemini from executing any queries that modify the database
            if not (query.startswith("select") or query.startswith("with")):
                return {
                    "columns" : [],
                    "rows" : [],
                    "row_count" : 0,
                    "error" : "Only read-only SELECT queries are allowed."
                }

            with self.connection.cursor() as cursor:
                cursor.execute(sql_query)

                if cursor.description is None:
                    return {
                        "columns": [],
                        "rows": [],
                        "row_count": 0,
                        "error": None
                    }

                columns = [column[0] for column in cursor.description]
                results = cursor.fetchmany(50)

                safe_results = json.loads(json.dumps(results, default=str))

                return {
                    "columns": columns,
                    "rows": safe_results,
                    "row_count": len(safe_results),
                    "error": None
                }
            
        except Exception as query_error:
                self.connection.rollback()
                # Returns an error message if the SQL query fails to execute
                return {
                    "columns": [],
                    "rows": [],
                    "row_count": 0,
                    "error": str(query_error)
                }

    def get_data_coverage(self, table_names: List[str], year: Optional[int] = None) -> Dict:
        """Check what data exists in the given tables before writing a query.

        Args:
            table_names: Tables to check. Valid names are races, results, pit_stops,
                lap_times, circuits, drivers, constructors and statuses.
            year: Optional season year (e.g. 2023) to also get row counts and
                missing values for that season only.

        Returns:
            A dict keyed by table name with year ranges, row counts, and
            missing-value counts. Unknown tables or database problems are
            reported under "error".
        """

        report = {}

        try:
            # "with self.connection" ends the transaction when it finishes (or rolls back on error)
            with self.connection:
                with self.connection.cursor() as cursor:
                    for table in table_names:
                        meta = self.TABLE_META.get(table)

                        # Skip names we don't know about instead of failing the whole report
                        if meta is None:
                            report[table] = {"error": f"'{table}' is not a recognized table"}
                            continue

                        from_clause = meta["from"]       # e.g. "results res JOIN races r ON ..."
                        year_column = meta["year_expr"]  # e.g. "r.year", or None
                        entry = {"year_scoped": year_column is not None}

                        if year_column is None:
                            # No year dimension (circuits, drivers, ...): just count all rows
                            cursor.execute(f"SELECT COUNT(*) FROM {from_clause}")
                            entry["total_rows"] = cursor.fetchone()[0]
                        else:
                            # Which seasons does this table cover?
                            cursor.execute(f"SELECT MIN({year_column}), MAX({year_column}) FROM {from_clause}")
                            min_year, max_year = cursor.fetchone()
                            entry["year_range"] = {"min": min_year, "max": max_year}

                            # How many rows exist for the requested season?
                            # The year is passed as a %s parameter, never pasted into the SQL.
                            if year is not None:
                                cursor.execute(
                                    f"SELECT COUNT(*) FROM {from_clause} WHERE {year_column} = %s", (year,)
                                )
                                entry["row_count_for_year"] = cursor.fetchone()[0]

                        # Count NULLs in each optional field (limited to the season if one was given)
                        missing_counts = {}
                        for field in meta["nullable_fields"]:
                            query = f"SELECT COUNT(*) FROM {from_clause} WHERE {field} IS NULL"
                            params = None
                            if year is not None and year_column is not None:
                                query += f" AND {year_column} = %s"
                                params = (year,)
                            cursor.execute(query, params)
                            field_name = field.split(".")[-1]  # "r.time" -> "time", for a cleaner key
                            missing_counts[field_name] = cursor.fetchone()[0]
                        entry["missing_value_counts"] = missing_counts

                        report[table] = entry

        except Exception as coverage_error:
            # Hand the problem back to Gemini as data instead of crashing the chat loop
            return {"error": f"Could not check data coverage: {coverage_error}"}

        return report