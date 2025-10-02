# Oracle Schema Comparator

**Compare Oracle database schemas across multiple environments (Dev, QA, Test, etc.) using Python.**

This tool helps DBAs and developers ensure consistency across environments by comparing tables, procedures, functions, triggers, packages, and grants/privileges.

---

## Features

- Compare **tables, views, sequences, procedures, functions, packages, triggers**  
- Detect **DDL differences** across environments  
- Compare **grants and privileges**, including **column-level and system object privileges**  
- Supports **any number of databases** (Dev, QA, Test, etc.)  
- Configurable via **YAML** file  
- Supports **Oracle Thick Mode** (Instant Client)  
- Outputs **detailed logs**  
- Modular and extensible for future enhancements (indexes, constraints, sequences)  

---

## Installation

1. Clone the repository:

```bash
git clone https://github.com/yourusername/oracle-schema-comparator.git
cd oracle-schema-comparator
```

2. Install dependencies:
```bash
pip install oracledb pyyaml
```

## Configuration

Create a config.yaml file to define your databases and schema owner. Example:
```bash
schema_owner: (your schema)
instant_client_dir: "C:/oracle/instantclient_21_19"

databases:
  DEV:
    host: ""
    port: 
    service: ""
    user: ""
    password: ""

  QA:
    host: ""
    port: 
    service: ""
    user: ""
    password: ""

  TEST:
    host: ""
    port: 
    service: ""
    user: ""
    password: ""
```

- schema_owner: The schema you want to compare
- instant_client_dir: Path to Oracle Instant Client
- databases: List of databases to compare (key = name, values = connection info)

## Usage
Run the comparison:
```bash
python compare_schema.py
```

- Logs will be saved automatically in the logs/ folder with timestamped filenames.
- The script compares DDL for objects and checks full grants/privileges.


## Requirements

- Python 3.11+
- oracledb Python package
- pyyaml Python package
- Oracle Instant Client 21c or higher
- Access to DBA views (DBA_TAB_PRIVS, DBA_COL_PRIVS) for full grants comparison

