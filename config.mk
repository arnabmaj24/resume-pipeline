# Your settings. The Makefile reads this file.

# Used for the uploaded file name: Arnab_Majumder_Resume.pdf. Recruiters see the file name.
CANDIDATE    := Arnab_Majumder

# Page limits: the master may run long; every tailored application must fit this many pages.
MASTER_PAGES := 2
APP_PAGES    := 1

# Required-keyword coverage below this percentage is a FAIL.
KEYWORD_MIN  := 80

# Bottom whitespace (inches) on the last page above which the checker warns that the page isn't filled.
MAX_GAP_IN   := 1.5

# Check codes to silence, space-separated, as the report prints them in [brackets].
# Example: contact.phone if you leave your phone number off on purpose.
CHECK_IGNORE :=
