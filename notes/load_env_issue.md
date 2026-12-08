# Problem Statement (Rewritten Clearly)

I have a FastAPI project with the following structure:

```
app/
│
├── main.py
├── database.py
└── .env
```

In database.py, I am trying to read an environment variable from the .env file using python-dotenv:

```
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
```

However, when I run the application or debug database.py, the value of DATABASE_URL is None, even though DATABASE_URL exists in the .env file.

Why is the value not being loaded, and how can I fix it?

# Solution

Possible Causes and Solutions
1. Incorrect Import

Make sure you are using:

from dotenv import load_dotenv


not:

from dotenv import load_env   # Wrong


and then:

load_dotenv()

2. .env File Not Found

load_dotenv() searches for a .env file starting from the current working directory, not necessarily the directory where database.py is located.

For example:

```
D:\Gan\
│
└── app
    ├── main.py
    ├── database.py
    └── .env
```

If you run:

# uvicorn app.main:app --reload


from:

# D:\Gan


then load_dotenv() may not find:

# D:\Gan\app\.env


automatically.

# Fix

Provide the exact path:

from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).parent / ".env"

load_dotenv(env_path)

DATABASE_URL = os.getenv("DATABASE_URL")


This ensures the .env file is loaded from the same folder as database.py.

3. Verify the .env Format

Correct:

DATABASE_URL=postgresql://postgres:password@localhost:5432/mydb


Wrong:

DATABASE_URL = postgresql://...


(Spaces around = can sometimes cause issues depending on formatting.)

4. Check if Variable Is Actually Loaded

Add:

from dotenv import load_dotenv
from pathlib import Path
import os

env_path = Path(__file__).parent / ".env"

print("Loading:", env_path)

load_dotenv(env_path)

print("DATABASE_URL =", os.getenv("DATABASE_URL"))


Expected output:

Loading: D:\Gan\app\.env
DATABASE_URL = postgresql://postgres:password@localhost:5432/mydb

5. Confirm Current Working Directory

Print:

import os

print(os.getcwd())


If you see:

D:\Gan


but your .env is in:

D:\Gan\app


then load_dotenv() without a path may not find it.

Recommended Production-Ready Solution

```
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

print(DATABASE_URL)
```

This works regardless of where you run:

uvicorn app.main:app --reload


from and avoids path-related issues.