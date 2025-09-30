import oracledb
import sys, os, re, yaml
from datetime import datetime

# -------------------- LOAD CONFIG --------------------
with open("config.yaml") as f:
    config = yaml.safe_load(f)

SCHEMA_OWNER = config["schema_owner"]
INSTANT_CLIENT_DIR = config.get("instant_client_dir")

# -------------------- THICK MODE --------------------
if INSTANT_CLIENT_DIR and os.path.isdir(INSTANT_CLIENT_DIR):
    oracledb.init_oracle_client(lib_dir=INSTANT_CLIENT_DIR)

# -------------------- LOGGING --------------------
LOG_FILE = f"logs/schema_compare_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
os.makedirs("logs", exist_ok=True)

class Logger:
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "w", encoding="utf-8")

    def write(self, msg):
        self.terminal.write(msg)
        self.log.write(msg)

    def flush(self):
        self.terminal.flush()
        self.log.flush()

sys.stdout = Logger(LOG_FILE)

# -------------------- CONNECTION --------------------
def get_connection(db_config):
    dsn = oracledb.makedsn(db_config["host"], db_config["port"], service_name=db_config["service"])
    return oracledb.connect(user=db_config["user"], password=db_config["password"], dsn=dsn)

# -------------------- FETCH OBJECTS --------------------
def fetch_objects(conn, schema_owner, obj_type):
    cursor = conn.cursor()
    cursor.execute(f"""
        SELECT object_name
        FROM all_objects
        WHERE owner='{schema_owner.upper()}' AND object_type='{obj_type.upper()}'
          AND object_name NOT LIKE 'BIN$%' AND object_name NOT LIKE 'CREATE$%' AND object_name NOT LIKE '%$%'
        ORDER BY object_name
    """)
    return [r[0] for r in cursor.fetchall()]

def fetch_ddl(conn, schema_owner, obj_name, obj_type):
    cursor = conn.cursor()
    try:
        cursor.execute(f"""
            SELECT DBMS_METADATA.GET_DDL('{obj_type.upper()}','{obj_name.upper()}','{schema_owner.upper()}') FROM dual
        """)
        ddl, = cursor.fetchone()
        return re.sub(r'  +',' ',ddl.upper().strip())
    except oracledb.DatabaseError:
        return None

# -------------------- FETCH GRANTS --------------------
def fetch_full_grants(conn, schema_owner):
    cursor = conn.cursor()
    cursor.execute(f"""
        SELECT privilege, grantee, grantable, grantor, table_name, NULL AS column_name
        FROM dba_tab_privs WHERE grantee='{schema_owner.upper()}'
        UNION ALL
        SELECT privilege, grantee, grantable, grantor, table_name, column_name
        FROM dba_col_privs WHERE grantee='{schema_owner.upper()}'
    """)
    grants = {}
    for priv, grantee, grantable, grantor, obj, col in cursor.fetchall():
        key = f"{obj}.{col}" if col else obj
        grants.setdefault(key, {}).setdefault(grantee, set()).add(priv)
    return grants

# -------------------- COMPARISON --------------------
def compare_objects(obj_type, db_conns):
    all_objects = {}
    for db_name, conn in db_conns.items():
        all_objects[db_name] = set(fetch_objects(conn, SCHEMA_OWNER, obj_type))

    union_objs = set().union(*all_objects.values())
    for obj in sorted(union_objs):
        missing = [db for db, objs in all_objects.items() if obj not in objs]
        if missing:
            print(f"[MISSING {obj_type}] {obj} missing in {', '.join(missing)}")
            continue

        ddls = {db: fetch_ddl(conn, SCHEMA_OWNER, obj, obj_type) for db, conn in db_conns.items()}
        if None in ddls.values():  # skip objects without DDL
            continue
        if len(set(ddls.values())) == 1:
            print(f"[MATCH] {obj_type} {obj} identical in all DBs")
        else:
            print(f"[DDL MISMATCH] {obj_type} {obj} differs among DBs")

def compare_grants(db_conns):
    all_grants = {db: fetch_full_grants(conn, SCHEMA_OWNER) for db, conn in db_conns.items()}
    all_objs = set().union(*[g.keys() for g in all_grants.values()])

    for obj in sorted(all_objs):
        all_grantees = set()
        for g in all_grants.values():
            all_grantees.update(g.get(obj, {}).keys())
        for grantee in sorted(all_grantees):
            priv_sets = {db: all_grants[db].get(obj, {}).get(grantee, set()) for db in db_conns.keys()}
            union_privs = set().union(*priv_sets.values())
            for db, privs in priv_sets.items():
                missing = union_privs - privs
                if missing:
                    print(f"[MISSING GRANT] {obj} privileges {missing} missing in {db} for {grantee}")

# -------------------- MAIN --------------------
if __name__ == "__main__":
    db_conns = {}
    for db_name, cfg in config["databases"].items():
        db_conns[db_name] = get_connection(cfg)

    object_types = ["TABLE","PROCEDURE","FUNCTION","TRIGGER","PACKAGE","PACKAGE BODY"]
    for obj_type in object_types:
        print(f"\n=== Comparing {obj_type}s ===")
        compare_objects(obj_type, db_conns)

    print("\n=== Comparing Grants/Privileges ===")
    compare_grants(db_conns)

    for conn in db_conns.values():
        conn.close()

    print(f"\nFull schema comparison finished. Log saved to '{LOG_FILE}'")
