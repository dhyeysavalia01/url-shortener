# random alphanumeric codes using Python's secrets module.

import string
import secrets

def generate_short_code(length = 7):
    characters = string.ascii_letters + string.digits # all alphabets[a-z, A-Z] and numbers[0-9]
    short_code = ''.join(secrets.choice(characters) for i in range(length))
    
    return short_code

# NOTE: Random generation alone does not guarantee uniqueness. 
# Our database's UNIQUE constraint protects against duplicate codes.