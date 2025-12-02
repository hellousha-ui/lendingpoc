from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User
from .borrower import Borrower
from .loan import Loan
from .employment import EmploymentInfo
from .property import PropertyInfo
from .documents import LoanDocument
from .payments import LoanPayment
from .underwriting import UnderwritingNote
