import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

GSTIN = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$", re.I)
PAN = re.compile(r"^[A-Z]{5}\d{4}[A-Z]$", re.I)
IFSC = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$", re.I)
DIAL_CODE = re.compile(r"^\+\d{1,4}$")


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _validate_dial_code(value: str) -> str:
    code = (value or "+91").strip()
    if not DIAL_CODE.match(code):
        raise ValueError("Invalid country dial code")
    return code


def _validate_mobile_for_code(mobile: str, dial_code: str) -> str:
    d = _digits(mobile)
    if dial_code == "+91":
        if len(d) != 10:
            raise ValueError("Mobile number must have 10 digits")
    elif not (7 <= len(d) <= 15):
        raise ValueError("Mobile number must have 7 to 15 digits")
    return mobile


class _Section(BaseModel):
    # The form may carry extra UI-only keys; ignore them rather than reject the request.
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class AccountIn(_Section):
    country: str
    state: str
    city: str
    representativeId: str | int | None = None
    partnerType: str
    designation: str
    firstName: str = Field(min_length=1)
    lastName: str = Field(min_length=1)
    email: EmailStr
    countryCode: str = "+91"
    mobile: str
    password: str = Field(min_length=8, max_length=128)
    confirmPassword: str

    @field_validator("countryCode")
    @classmethod
    def _country_code(cls, v: str) -> str:
        return _validate_dial_code(v)

    @field_validator("mobile")
    @classmethod
    def _mobile(cls, v: str, info) -> str:
        return _validate_mobile_for_code(v, info.data.get("countryCode", "+91"))


class BusinessIn(_Section):
    gstin: str
    pan: str
    entityType: str
    yearEstablished: str
    legalName: str = Field(min_length=1)
    tradeName: str = ""
    pin: str
    city: str
    district: str
    state: str
    address: str
    godownSame: bool = False
    godownAddress: str = ""
    premises: str = ""
    rentAgreement: str = ""
    officePhoneCode: str = "+91"
    officePhone: str
    officeEmail: EmailStr
    website: str = ""
    contactPerson: str
    contactDesignation: str
    contactMobileCode: str = "+91"
    contactMobile: str

    @field_validator("officePhoneCode", "contactMobileCode")
    @classmethod
    def _biz_codes(cls, v: str) -> str:
        return _validate_dial_code(v)

    @field_validator("gstin")
    @classmethod
    def _gstin(cls, v: str) -> str:
        if not GSTIN.match(v):
            raise ValueError("Invalid GSTIN")
        return v.upper()

    @field_validator("pan")
    @classmethod
    def _pan(cls, v: str) -> str:
        if not PAN.match(v):
            raise ValueError("Invalid PAN")
        return v.upper()

    @field_validator("pin")
    @classmethod
    def _pin(cls, v: str) -> str:
        if len(_digits(v)) != 6:
            raise ValueError("PIN code must have 6 digits")
        return v


class PersonIn(_Section):
    fullName: str
    designation: str
    pan: str
    aadhaar: str
    mobileCode: str = "+91"
    mobile: str
    email: EmailStr

    @field_validator("mobileCode")
    @classmethod
    def _person_code(cls, v: str) -> str:
        return _validate_dial_code(v)
    address: str
    panCard: str = ""
    aadhaarCard: str = ""
    photo: str = ""
    signature: str = ""

    @field_validator("pan")
    @classmethod
    def _pan(cls, v: str) -> str:
        if not PAN.match(v):
            raise ValueError("Invalid PAN")
        return v.upper()

    @field_validator("aadhaar")
    @classmethod
    def _aadhaar(cls, v: str) -> str:
        if len(_digits(v)) != 12:
            raise ValueError("Aadhaar must have 12 digits")
        return v


class BankIn(_Section):
    holder: str
    bankName: str
    branch: str
    accountNumber: str
    confirmAccountNumber: str
    accountType: str
    ifsc: str
    micr: str = ""
    cancelledCheque: str = ""
    statement: str = ""
    chequeNumber: str
    chequeBank: str
    chequeAccount: str
    chequeScan: str = ""

    @field_validator("ifsc")
    @classmethod
    def _ifsc(cls, v: str) -> str:
        if not IFSC.match(v):
            raise ValueError("Invalid IFSC")
        return v.upper()

    @field_validator("accountNumber")
    @classmethod
    def _acct(cls, v: str) -> str:
        if not re.fullmatch(r"\d{9,18}", v):
            raise ValueError("Invalid account number")
        return v


class FinancialYearIn(_Section):
    year: str
    turnover: str = ""
    profit: str = ""
    networth: str = ""


class ProfileIn(_Section):
    natureOfBusiness: str
    retailers: str
    otherBrands: str = ""
    areas: str
    staff: str
    godownArea: str = ""
    monthlyPurchase: str
    company: str
    productLines: list[str] = []
    financials: list[FinancialYearIn] = []
    balanceSheets: str = ""


class ReferenceIn(_Section):
    name: str = ""
    contact: str = ""
    phone: str = ""
    address: str = ""
    annual: str = ""


class ReferencesIn(_Section):
    suppliers: list[ReferenceIn] = Field(min_length=2)
    customers: list[ReferenceIn] = Field(min_length=2)


class DeclarationIn(_Section):
    signatory: str
    designation: str
    place: str
    date: str = ""
    signature: str = ""
    accepted: bool


class ApplicationIn(_Section):
    account: AccountIn
    business: BusinessIn
    people: list[PersonIn] = Field(min_length=1)
    bank: BankIn
    profile: ProfileIn
    references: ReferencesIn
    declaration: DeclarationIn
    googleRegistrationToken: str | None = None

    def check_consistency(self) -> list[str]:
        errors: list[str] = []
        if self.account.password != self.account.confirmPassword:
            errors.append("Passwords do not match")
        if self.bank.accountNumber != self.bank.confirmAccountNumber:
            errors.append("Account numbers do not match")
        if not self.declaration.accepted:
            errors.append("The declaration must be accepted")
        return errors


class ApplicationOut(BaseModel):
    application_id: str
    status: str
