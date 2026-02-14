import base64
import os
import json
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from collections import namedtuple
import hashlib

# Define the expected decoded content for a valid license
LICENSE_FILE_NAME = "custom_id.txt" # This should be in the same directory as main.py

# LicenseStatus namedtuple for detailed validation results
LicenseStatus = namedtuple("LicenseStatus", ["is_valid", "data", "message"])


def get_system_id() -> str:
    """
    Generates a unique system ID. For simplicity, uses MAC address.
    Note: MAC address can be changed, so this is not truly tamper-proof
    for a high-security licensing scheme without further measures.
    """
    try:
        # Use MAC address (uuid.getnode returns it as an integer)
        # Convert to hexadecimal string for easier handling
        mac_address = hex(uuid.getnode())
        return mac_address
    except Exception:
        # Fallback if MAC address is not available or an error occurs
        # A more robust solution might generate a fallback UUID and store it
        return "UNKNOWN_SYSTEM_ID"

def _generate_checksum(data: Dict[str, Any]) -> str:
    """Generates a simple SHA256 checksum for the license data."""
    # Convert data to a sorted JSON string to ensure consistent checksum
    json_string = json.dumps(data, sort_keys=True)
    return hashlib.sha256(json_string.encode('utf-8')).hexdigest()

def encode_license_data(license_data: Dict[str, Any]) -> str:
    """
    Encodes the given license data (dict) with a checksum and Base64.
    """
    data_with_checksum = license_data.copy()
    data_with_checksum['checksum'] = _generate_checksum(license_data)
    
    json_string = json.dumps(data_with_checksum)
    encoded_bytes = base64.b64encode(json_string.encode('utf-8'))
    return encoded_bytes.decode('utf-8')

def decode_license_data(encoded_data: str) -> Optional[Dict[str, Any]]:
    """
    Decodes the given Base64 encoded string data and verifies its checksum.
    Returns the decoded dictionary if valid, None otherwise.
    """
    try:
        decoded_bytes = base64.b64decode(encoded_data.encode('utf-8'))
        json_string = decoded_bytes.decode('utf-8')
        data_with_checksum = json.loads(json_string)

        if 'checksum' not in data_with_checksum:
            return None # Checksum missing

        received_checksum = data_with_checksum.pop('checksum') # Remove checksum before recalculating
        
        # Recalculate checksum on the data received (without its own checksum field)
        calculated_checksum = _generate_checksum(data_with_checksum)

        if received_checksum == calculated_checksum:
            return data_with_checksum
        else:
            return None # Checksum mismatch
    except (base64.binascii.Error, UnicodeDecodeError, json.JSONDecodeError):
        return None

def check_license_file() -> LicenseStatus:
    """
    Checks for the presence of the license file, decodes it, and validates its content.
    Returns a LicenseStatus namedtuple.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    license_file_path = os.path.join(script_dir, LICENSE_FILE_NAME)

    if not os.path.exists(license_file_path):
        return LicenseStatus(False, None, "License file not found.")

    try:
        with open(license_file_path, 'r', encoding='utf-8') as f:
            encoded_content = f.read().strip()

        license_data = decode_license_data(encoded_content)

        if license_data is None:
            return LicenseStatus(False, None, "Invalid license file content or checksum mismatch.")

        # --- Validate required fields ---
        required_fields = ['system_id', 'installation_date', 'firm_details', 'subscription_details']
        if not all(field in license_data for field in required_fields):
            return LicenseStatus(False, license_data, "License file missing required fields.")
        
        required_sub_fields = ['type', 'start_date', 'expiry_date']
        if not all(field in license_data['subscription_details'] for field in required_sub_fields):
            return LicenseStatus(False, license_data, "License file missing required subscription details.")

        # --- Validate System ID ---
        actual_system_id = get_system_id()
        if license_data['system_id'] != actual_system_id:
            return LicenseStatus(False, license_data, f"License bound to another system. (Expected: {actual_system_id}, Found: {license_data['system_id']})")
        
        # --- Validate Expiry Date ---
        try:
            expiry_date_str = license_data['subscription_details']['expiry_date']
            expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d')
            if expiry_date < datetime.now():
                return LicenseStatus(False, license_data, f"License has expired on {expiry_date_str}.")
        except ValueError:
            return LicenseStatus(False, license_data, "Invalid expiry date format in license file.")

        # If all checks pass
        return LicenseStatus(True, license_data, "License is valid and active.")

    except Exception as e:
        return LicenseStatus(False, None, f"Error reading or validating license file: {e}")

# Example usage (for developer to generate the file)
if __name__ == "__main__":
    current_system_id = get_system_id()
    print(f"Current System ID: {current_system_id}")

    # Example: Generate a license for the current system, valid for 1 year
    example_license_data = {
        "system_id": current_system_id,
        "installation_date": datetime.now().strftime('%Y-%m-%d'),
        "firm_details": {
            "name": "My Awesome Firm",
            "contact": "contact@myfirm.com",
            "license_holder": "John Doe"
        },
        "subscription_details": {
            "type": "Pro Annual",
            "start_date": datetime.now().strftime('%Y-%m-%d'),
            "expiry_date": (datetime.now() + timedelta(days=365)).strftime('%Y-%m-%d')
        }
    }

    encoded_license = encode_license_data(example_license_data)
    print(f"\nEncoded license content:\n{encoded_license}\n")
    
    # To save this encoded_license to `custom_id.txt` for testing:
    license_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), LICENSE_FILE_NAME)
    try:
        with open(license_file_path, 'w', encoding='utf-8') as f:
            f.write(encoded_license)
        print(f"Example license file '{LICENSE_FILE_NAME}' created at {license_file_path}")
        print("To test the licensed version, ensure this file is present.")
        print("To test the trial version, delete this file or use an invalid license.")
    except Exception as e:
        print(f"Error creating example license file: {e}")

    # Test the validation
    status = check_license_file()
    print(f"\nLicense check result: {status.is_valid}")
    print(f"Message: {status.message}")
    if status.data:
        print(f"License Data: {status.data}")
