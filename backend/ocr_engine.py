from paddleocr import PaddleOCR
import re

# Initialize once — do NOT re-init per request (slow)
ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)

def extract_pan_details(image_path: str) -> dict:
    """
    Runs PaddleOCR on PAN card image and extracts:
    - first_name
    - last_name
    - date_of_birth
    - pan_number
    """
    result = ocr.ocr(image_path, cls=True)

    # Flatten all detected text lines
    lines = []
    if result:
        for block in result:
            if block is None:
                continue
            if hasattr(block, '__iter__'):
                for item in block:
                    if isinstance(item, dict):
                        text = item.get('rec_text', '')
                        if text:
                            lines.append(text.strip())
                    elif isinstance(item, (list, tuple)) and len(item) >= 2:
                        rec = item[1]
                        if isinstance(rec, (list, tuple)) and len(rec) >= 1:
                            lines.append(str(rec[0]).strip())
                        elif isinstance(rec, str):
                            lines.append(rec.strip())
            elif isinstance(block, str):
                lines.append(block.strip())

    # Filter out empty lines
    lines = [l for l in lines if l]

    print(f"📄 OCR Raw Lines: {lines}")

    first_name = None
    last_name = None
    dob = None
    pan_number = None

    # --- Extract PAN number ---
    # Handles both "PAN:BBCPK8321M" and "PAN: BBCPK8321M" and bare PAN format
    pan_pattern = re.compile(r'[A-Z]{5}[0-9]{4}[A-Z]')
    for line in lines:
        # Try to extract from "PAN:XXXXX" format
        pan_match = re.search(r'PAN[:\s]*([A-Z]{5}[0-9]{4}[A-Z])', line.upper().replace(' ', ''))
        if pan_match:
            pan_number = pan_match.group(1)
            break
        # Try bare PAN format
        bare_match = pan_pattern.search(line.upper().replace(' ', ''))
        if bare_match:
            pan_number = bare_match.group()
            break

    # --- Extract DOB ---
    dob_pattern = re.compile(r'\b(\d{2}[/\-]\d{2}[/\-]\d{4})\b')
    for line in lines:
        dob_match = dob_pattern.search(line)
        if dob_match:
            dob = dob_match.group(1)
            break

    # --- Extract Name ---
    # PAN card layout (Indian):
    #   Header lines: INCOME TAX DEPARTMENT, GOVT OF INDIA  (we skip everything before/including these)
    #   Line 1 (ALL CAPS):   SURNAME    e.g. AKKINENI, NANDAMURI, KALYAN
    #   Line 2 (Title Case): FIRST NAME e.g. Siddharth, Kalyan
    # OCR often produces garbage lines like 'aerlle', 'HROR', 'faHTST' at the top — skip those.

    skip_keywords = {
        'income', 'tax', 'department', 'govt', 'india', 'permanent',
        'account', 'number', 'pan', 'signature', 'date', 'birth',
        'father', 'name', 'fahtst', 'roe', 'of', 'the', 'government',
        'taxdepartment'
    }

    # Find the index of the header line so we only look at lines AFTER it
    header_index = 0
    for i, line in enumerate(lines):
        if any(kw in line.lower() for kw in ['income', 'govt', 'taxdepartment']):
            header_index = i
            break

    # Only consider lines after the header
    lines_after_header = lines[header_index + 1:]
    print(f"📋 Lines after header: {lines_after_header}")

    def is_valid_name(text):
        """Return True if text looks like a real name."""
        clean = text.strip()
        # Must be letters only (and spaces)
        if not re.match(r'^[A-Za-z][A-Za-z\s]+$', clean):
            return False
        # Must be at least 4 characters (filters 'ROE', 'OF', etc.)
        if len(clean.replace(' ', '')) < 4:
            return False
        # Skip known non-name keywords
        words = clean.lower().split()
        if any(w in skip_keywords for w in words):
            return False
        # Skip lines that look like OCR garbage: mixed random case like 'aerlle', 'faHTST'
        # Valid names are either ALL CAPS or Proper Case (first letter cap, rest lower)
        if not (clean == clean.upper() or re.match(r'^[A-Z][a-z]+(\s[A-Z][a-z]+)*$', clean)):
            return False
        return True

    caps_names = []   # ALL CAPS → surname
    mixed_names = []  # Title Case → first name

    for line in lines_after_header:
        clean = line.strip()
        if not is_valid_name(clean):
            continue
        if clean == clean.upper():
            caps_names.append(clean)
        else:
            mixed_names.append(clean)

    print(f"🔤 Caps (surname) candidates: {caps_names}")
    print(f"🔤 Mixed (firstname) candidates: {mixed_names}")

    # Indian PAN card layout:
    #   First ALL-CAPS line  = FIRST NAME  (e.g. KALYAN)
    #   Second ALL-CAPS line = LAST NAME   (e.g. NANDAMURI)
    #   Mixed-case line is the handwritten signature — IGNORE it
    if len(caps_names) >= 2:
        first_name = caps_names[0].capitalize()
        last_name = caps_names[1].capitalize()
    elif len(caps_names) == 1:
        parts = caps_names[0].split()
        if len(parts) >= 2:
            first_name = parts[0].capitalize()
            last_name = parts[1].capitalize()
        else:
            first_name = caps_names[0].capitalize()
            single_mixed = [m for m in mixed_names if len(m.split()) == 1]
            if single_mixed:
                last_name = single_mixed[0].capitalize()
    elif mixed_names:
        parts = mixed_names[0].split()
        first_name = parts[0].capitalize() if parts else None
        last_name = parts[1].capitalize() if len(parts) > 1 else None

    print(f"✅ Extracted → First: {first_name}, Last: {last_name}, DOB: {dob}, PAN: {pan_number}")

    return {
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": dob,
        "pan_number": pan_number,
        "raw_lines": lines
    }
