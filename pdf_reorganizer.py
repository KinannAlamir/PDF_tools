from io import BytesIO

import PyPDF2
import streamlit as st


def merge_pdfs(main_pdf, insert_pdfs, insert_positions, custom_orders=None):
    """Merge PDFs by inserting PDFs at specified positions with custom ordering."""
    try:
        output = PyPDF2.PdfWriter()
        main_reader = PyPDF2.PdfReader(main_pdf)

        # Get total pages in main PDF
        main_pages = len(main_reader.pages)

        # Create a list of insertions sorted by position and custom order
        insertions_by_position = {}
        for pdf_name, pdf_file, position in zip(
            insert_pdfs.keys(), insert_pdfs.values(), insert_positions
        ):
            if position not in insertions_by_position:
                insertions_by_position[position] = []
            insertions_by_position[position].append((pdf_name, pdf_file))

        # Apply custom ordering if provided
        if custom_orders:
            for position, custom_order in custom_orders.items():
                if position in insertions_by_position:
                    # Reorder according to user preference
                    ordered_insertions = []
                    for pdf_name in custom_order:
                        for name, file in insertions_by_position[position]:
                            if name == pdf_name:
                                ordered_insertions.append((name, file))
                                break
                    insertions_by_position[position] = ordered_insertions

        # Add main PDF pages with insertion points
        all_pages = []
        for i in range(main_pages):
            all_pages.append(("main", i))

            # Check if we need to insert PDFs after this page
            current_position = i + 1
            if current_position in insertions_by_position:
                for pdf_name, pdf_file in insertions_by_position[current_position]:
                    try:
                        insert_reader = PyPDF2.PdfReader(pdf_file)
                        for j in range(len(insert_reader.pages)):
                            all_pages.append(("insert", pdf_name, j))
                    except Exception as e:
                        st.error(f"Error reading {pdf_name}: {str(e)}")
                        continue

        # Build the final PDF
        insert_readers = {}
        for name, pdf in insert_pdfs.items():
            try:
                insert_readers[name] = PyPDF2.PdfReader(pdf)
            except Exception as e:
                st.error(f"Error preparing {name}: {str(e)}")
                continue

        for page_info in all_pages:
            try:
                if page_info[0] == "main":
                    output.add_page(main_reader.pages[page_info[1]])
                else:
                    pdf_name, page_num = page_info[1], page_info[2]
                    if pdf_name in insert_readers:
                        output.add_page(insert_readers[pdf_name].pages[page_num])
            except Exception as e:
                st.warning(f"Error adding page: {str(e)}")
                continue

        return output

    except Exception as e:
        st.error(f"General error during merge: {str(e)}")
        return None


def main():
    """Main application function."""
    st.set_page_config(page_title="PDF Reorganizer", layout="wide")

    st.title("PDF Reorganizer")
    st.write("Insert multiple PDFs into a main PDF at specific positions")

    # Upload main PDF
    st.header("1. Main PDF")
    main_pdf = st.file_uploader("Choose the main PDF", type="pdf", key="main")

    if main_pdf:
        try:
            main_reader = PyPDF2.PdfReader(main_pdf)
            st.success(f"Main PDF loaded: {len(main_reader.pages)} pages")
        except Exception as e:
            st.error(f"Error reading main PDF: {str(e)}")
            main_pdf = None

    # Upload PDFs to insert
    st.header("2. PDFs to Insert")
    insert_files = st.file_uploader(
        "Choose PDFs to insert", type="pdf", accept_multiple_files=True, key="insert"
    )

    if insert_files:
        st.write(f"Number of PDFs to insert: {len(insert_files)}")

        # Show inserted PDFs info
        valid_files = []
        for pdf in insert_files:
            try:
                reader = PyPDF2.PdfReader(pdf)
                num_pages = len(reader.pages)
                st.write(f"- {pdf.name}: {num_pages} pages")
                valid_files.append(pdf)
            except Exception as e:
                st.error(f"Error reading PDF {pdf.name}: {str(e)}")
                st.write(f"- {pdf.name}: Invalid file")

        # Update insert_files to only include valid files
        insert_files = valid_files

    # Configure insertion positions
    if main_pdf and insert_files:
        st.header("3. Configure Insertion Positions")

        try:
            main_pages = len(PyPDF2.PdfReader(main_pdf).pages)
            insert_positions = {}

            st.write(f"The main PDF has {main_pages} pages")
            st.write("Choose after which page to insert each PDF:")

            for pdf in insert_files:
                col1, col2 = st.columns([1, 1])
                with col1:
                    st.write(f"**{pdf.name}**")
                with col2:
                    position = st.selectbox(
                        "Insert after page:",
                        range(main_pages + 1),
                        key=f"pos_{pdf.name}",
                        format_func=lambda x: f"Page {x}" if x > 0 else "At beginning",
                    )
                    insert_positions[pdf.name] = position

            # Check for multiple PDFs at same position
            position_counts = {}
            for pdf_name, position in insert_positions.items():
                if position not in position_counts:
                    position_counts[position] = []
                position_counts[position].append(pdf_name)

            # Show warnings for multiple insertions at same position
            multiple_position_groups = {}
            for position, pdf_names in position_counts.items():
                if len(pdf_names) > 1:
                    position_text = f"page {position}" if position > 0 else "beginning"
                    st.warning(
                        f"Multiple PDFs will be inserted after {position_text}: "
                        f"{', '.join(pdf_names)}"
                    )

                    # Allow user to reorder PDFs at the same position
                    st.write(f"**Reorder insertion after {position_text}:**")

                    # Initialize session state for this position if not exists
                    session_key = f"pdf_order_{position}"
                    if session_key not in st.session_state:
                        st.session_state[session_key] = pdf_names.copy()

                    # Create reordering interface
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write("**Current order:**")
                        current_order = st.session_state[session_key]

                        for i, pdf_name in enumerate(current_order):
                            subcol1, subcol2, subcol3, subcol4 = st.columns(
                                [0.5, 2.5, 0.5, 0.5]
                            )

                            with subcol1:
                                st.write(f"{i + 1}.")
                            with subcol2:
                                st.write(f"{pdf_name}")
                            with subcol3:
                                if i > 0 and st.button(
                                    "Up", key=f"up_{position}_{i}", help="Move up"
                                ):
                                    # Swap with previous
                                    current_order[i], current_order[i - 1] = (
                                        current_order[i - 1],
                                        current_order[i],
                                    )
                                    st.session_state[session_key] = current_order
                                    st.rerun()
                            with subcol4:
                                if i < len(current_order) - 1 and st.button(
                                    "Down",
                                    key=f"down_{position}_{i}",
                                    help="Move down",
                                ):
                                    # Swap with next
                                    current_order[i], current_order[i + 1] = (
                                        current_order[i + 1],
                                        current_order[i],
                                    )
                                    st.session_state[session_key] = current_order
                                    st.rerun()

                    with col2:
                        st.write("**Actions:**")
                        if st.button("Reset", key=f"reset_{position}"):
                            st.session_state[session_key] = pdf_names.copy()
                            st.rerun()

                    # Store the final order
                    multiple_position_groups[position] = st.session_state[session_key]

                    # Show the final order
                    st.info(
                        f"Final order: {' -> '.join(st.session_state[session_key])}"
                    )
                    st.divider()

            # Generate merged PDF
            if st.button("Generate Merged PDF", type="primary"):
                try:
                    # Prepare insert PDFs dictionary
                    insert_pdfs_dict = {pdf.name: pdf for pdf in insert_files}
                    positions = [insert_positions[pdf.name] for pdf in insert_files]

                    # Merge PDFs
                    merged_pdf = merge_pdfs(
                        main_pdf,
                        insert_pdfs_dict,
                        positions,
                        multiple_position_groups,
                    )

                    if merged_pdf is not None:
                        # Save to BytesIO
                        output_buffer = BytesIO()
                        merged_pdf.write(output_buffer)
                        output_buffer.seek(0)

                        st.success("PDF merged successfully!")

                        # Download button
                        st.download_button(
                            label="Download Merged PDF",
                            data=output_buffer.getvalue(),
                            file_name="merged_pdf.pdf",
                            mime="application/pdf",
                        )
                    else:
                        st.error("Unable to generate merged PDF due to errors.")

                except Exception as e:
                    st.error(f"Error during merge: {str(e)}")

        except Exception as e:
            st.error(f"Error reading main PDF: {str(e)}")

    # Instructions sidebar
    st.sidebar.header("Instructions")
    st.sidebar.write("""
    1. **Upload main PDF** - The base document
    2. **Add PDFs to insert** - Documents to integrate
    3. **Configure positions** - Choose where to insert each PDF
    4. **Reorder if necessary** - Use Up/Down buttons when multiple PDFs are at
       same position
    5. **Generate result** - Download the final PDF

    **Note:**
    - When multiple PDFs are inserted at the same position, you can customize
      their order
    - Use Up and Down buttons to reorganize
    - A warning displays with reorganization options
    """)

    st.sidebar.header("Usage Examples")
    st.sidebar.write("""
    **Simple case:**
    - Main PDF: report.pdf (10 pages)
    - Insert annex1.pdf after page 3
    - Insert annex2.pdf after page 7
    - Result: pages 1-3, annex1, pages 4-7, annex2, pages 8-10

    **Multiple insertions with reordering:**
    - Main PDF: report.pdf (5 pages)
    - Insert doc1.pdf AND doc2.pdf after page 2
    - Choose order: doc2 then doc1
    - Result: pages 1-2, doc2, doc1, pages 3-5
    """)


if __name__ == "__main__":
    main()
