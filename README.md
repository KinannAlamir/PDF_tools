# PDF Reorganizer

A Streamlit-based tool for merging and reorganizing PDF documents by inserting multiple PDFs into a main document at specific positions.

## What it does

The PDF Reorganizer allows you to:
- Take a main PDF document as a base
- Insert multiple other PDF documents at specific page positions
- Control the order of insertion when multiple PDFs are inserted at the same position
- Generate a single merged PDF with all documents properly organized

## How it works

The application uses PyPDF2 to:
1. Read the main PDF and extract its page structure
2. Process each PDF to be inserted and validate it
3. Allow users to specify insertion positions (after which page each PDF should be inserted)
4. Handle cases where multiple PDFs are inserted at the same position by providing reordering controls
5. Merge all documents into a single output PDF maintaining the specified order

## Features

- **Multi-file upload**: Support for uploading multiple PDFs simultaneously
- **Position control**: Choose exactly where each PDF should be inserted
- **Order management**: When multiple PDFs are inserted at the same position, reorder them with Up/Down controls
- **Error handling**: Validates PDF files and provides clear error messages
- **Download**: Generate and download the merged PDF instantly

## Installation

### Using uv (recommended)

1. Make sure you have [uv](https://github.com/astral-sh/uv) installed
2. Navigate to the project directory
3. Install dependencies:
   ```bash
   uv sync
   ```

### Using pip (alternative)

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -e .
   ```

## Usage

### With uv:
```bash
uv run streamlit run pdf_reorganizer.py
```

### With pip:
```bash
streamlit run pdf_reorganizer.py
```

## Step-by-step Guide

1. **Upload your main PDF**: This serves as the base document

2. **Upload PDFs to insert**: Select one or more PDFs that you want to insert into the main document

3. **Configure positions**: For each PDF to insert, choose after which page it should be placed:
   - "At beginning" = before page 1
   - "Page 1" = after page 1
   - etc.

4. **Reorder if needed**: If multiple PDFs are set to insert at the same position, use the Up/Down buttons to arrange their order

5. **Generate and download**: Click "Generate Merged PDF" and download the result

## Example Use Cases

### Simple Document Assembly
- Main document: Annual Report (20 pages)
- Insert Executive Summary after page 1
- Insert Financial Appendix after page 15
- Result: Cover + Executive Summary + Main Report + Financial Appendix

### Complex Multi-Document Merge
- Main document: Project Proposal (10 pages)
- Insert Budget Document and Timeline Document both after page 5
- Choose order: Timeline first, then Budget
- Result: Proposal (pages 1-5) + Timeline + Budget + Proposal (pages 6-10)

## Development

### Code Quality

This project uses ruff for linting and formatting:

```bash
# Install development dependencies
uv sync --dev

# Run linting and formatting
uv run ruff check .
uv run ruff format .
```

## Technical Details

- **PDF Processing**: Uses PyPDF2 for reading and writing PDF documents
- **Web Interface**: Built with Streamlit for easy browser-based interaction
- **Memory Management**: Processes files in memory using BytesIO for efficient handling
- **Error Recovery**: Continues processing even if individual PDFs have issues

## Requirements

- Python 3.8+
- streamlit>=1.28.0
- PyPDF2>=3.0.0

## Limitations

- Large PDF files may take longer to process
- Some PDF features (forms, annotations) may not be preserved perfectly
- Output file size is the sum of all input files

## Troubleshooting

### Common Issues

1. **"No such file or directory" error**: Make sure you're in the correct directory and dependencies are installed
2. **PDF reading errors**: Ensure your PDF files are not corrupted and not password-protected
3. **Memory issues with large files**: Try processing smaller batches of PDFs
