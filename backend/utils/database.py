import pyodbc

def get_db_connection():
    """Create database connection - TRY EACH CONNECTION STRING UNTIL ONE WORKS"""
    
    # Try these connection strings in order
    connection_strings = [
        # Option 1: SQLEXPRESS with ODBC Driver 17
        "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\\SQLEXPRESS;DATABASE=HarvestHub;Trusted_Connection=yes;",
        
        # Option 2: SQLEXPRESS with SQL Server driver
        "DRIVER={SQL Server};SERVER=localhost\\SQLEXPRESS;DATABASE=HarvestHub;Trusted_Connection=yes;",
        
        # Option 3: Default instance with ODBC Driver 17
        "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=HarvestHub;Trusted_Connection=yes;",
        
        # Option 4: Default instance with SQL Server driver
        "DRIVER={SQL Server};SERVER=localhost;DATABASE=HarvestHub;Trusted_Connection=yes;",
        
        # Option 5: Using (local)
        "DRIVER={SQL Server};SERVER=(local);DATABASE=HarvestHub;Trusted_Connection=yes;",
    ]
    
    for conn_str in connection_strings:
        try:
            connection = pyodbc.connect(conn_str, timeout=5)
            print(f"✅ Connected successfully using: {conn_str[:50]}...")
            return connection
        except pyodbc.Error:
            continue
    
    print("❌ Could not connect with any connection string")
    return None


def execute_query(query, params=None):
    """Execute SELECT or INSERT/UPDATE/DELETE and return appropriate result"""
    connection = get_db_connection()
    if not connection:
        print("ERROR: No DB connection")
        return None
    
    cursor = None
    try:
        cursor = connection.cursor()
        query_sql_server = query.replace('%s', '?')
        cursor.execute(query_sql_server, params or ())

        # Case 1. SELECT query
        if query_sql_server.strip().upper().startswith("SELECT"):
            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()
            results = [dict(zip(columns, row)) for row in rows]
            return results

        # Case 2. INSERT query
        if query_sql_server.strip().upper().startswith("INSERT"):
            connection.commit()
            
            # Get the inserted ID using @@IDENTITY
            cursor.execute("SELECT CAST(@@IDENTITY AS INT) AS id")
            result = cursor.fetchone()
            inserted_id = result[0] if result and result[0] else None
            
            if inserted_id:
                print(f"✅ INSERT successful, returned ID: {inserted_id}")
            else:
                print("⚠️ INSERT completed but no ID returned")
            
            return inserted_id

        # Case 3. UPDATE or DELETE
        connection.commit()
        rows_affected = cursor.rowcount
        
        print(f"✅ {query_sql_server.split()[0]} successful, {rows_affected} rows affected")
        return rows_affected

    except pyodbc.Error as err:
        print(f"❌ Query execution error: {err}")
        print(f"Query: {query}")
        print(f"Params: {params}")
        if connection:
            try:
                connection.rollback()
            except:
                pass
        return None
    finally:
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if connection:
            try:
                connection.close()
            except:
                pass