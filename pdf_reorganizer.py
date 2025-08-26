import streamlit as st
import PyPDF2
from io import BytesIO
import zipfile

def merge_pdfs(main_pdf, insert_pdfs, insert_positions, custom_orders=None):
    """Merge PDFs by inserting PDFs at specified positions with custom ordering"""
    try:
        output = PyPDF2.PdfWriter()
        main_reader = PyPDF2.PdfReader(main_pdf)
        
        # Get total pages in main PDF
        main_pages = len(main_reader.pages)
        
        # Create a list of all pages with insertions
        all_pages = []
        
        # Create a list of insertions sorted by position and custom order
        insertions_by_position = {}
        for pdf_name, pdf_file, position in zip(insert_pdfs.keys(), insert_pdfs.values(), insert_positions):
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
        for i in range(main_pages):
            all_pages.append(('main', i))
            
            # Check if we need to insert PDFs after this page
            current_position = i + 1
            if current_position in insertions_by_position:
                for pdf_name, pdf_file in insertions_by_position[current_position]:
                    try:
                        insert_reader = PyPDF2.PdfReader(pdf_file)
                        for j in range(len(insert_reader.pages)):
                            all_pages.append(('insert', pdf_name, j))
                    except Exception as e:
                        st.error(f"Erreur lors de la lecture de {pdf_name}: {str(e)}")
                        continue
        
        # Build the final PDF
        insert_readers = {}
        for name, pdf in insert_pdfs.items():
            try:
                insert_readers[name] = PyPDF2.PdfReader(pdf)
            except Exception as e:
                st.error(f"Erreur lors de la préparation de {name}: {str(e)}")
                continue
        
        for page_info in all_pages:
            try:
                if page_info[0] == 'main':
                    output.add_page(main_reader.pages[page_info[1]])
                else:
                    pdf_name, page_num = page_info[1], page_info[2]
                    if pdf_name in insert_readers:
                        output.add_page(insert_readers[pdf_name].pages[page_num])
            except Exception as e:
                st.warning(f"Erreur lors de l'ajout d'une page: {str(e)}")
                continue
        
        return output
        
    except Exception as e:
        st.error(f"Erreur générale lors de la fusion: {str(e)}")
        return None

st.set_page_config(page_title="Réorganisateur de PDF", layout="wide")

st.title("📄 Réorganisateur de PDF")
st.write("Insérez plusieurs PDFs dans un PDF principal à des positions spécifiques")

# Upload main PDF
st.header("1. PDF Principal")
main_pdf = st.file_uploader("Choisissez le PDF principal", type="pdf", key="main")

if main_pdf:
    try:
        main_reader = PyPDF2.PdfReader(main_pdf)
        st.success(f"PDF principal chargé: {len(main_reader.pages)} pages")
    except Exception as e:
        st.error(f"Erreur lors de la lecture du PDF principal: {str(e)}")
        main_pdf = None

# Upload PDFs to insert
st.header("2. PDFs à insérer")
insert_files = st.file_uploader(
    "Choisissez les PDFs à insérer", 
    type="pdf", 
    accept_multiple_files=True,
    key="insert"
)

if insert_files:
    st.write(f"Nombre de PDFs à insérer: {len(insert_files)}")
    
    # Show inserted PDFs info
    valid_files = []
    for i, pdf in enumerate(insert_files):
        try:
            reader = PyPDF2.PdfReader(pdf)
            num_pages = len(reader.pages)
            st.write(f"- {pdf.name}: {num_pages} pages")
            valid_files.append(pdf)
        except Exception as e:
            st.error(f"Erreur lors de la lecture du PDF {pdf.name}: {str(e)}")
            st.write(f"- {pdf.name}: ❌ Fichier non valide")
    
    # Update insert_files to only include valid files
    insert_files = valid_files

# Configure insertion positions
if main_pdf and insert_files:
    st.header("3. Configuration des positions d'insertion")
    
    try:
        main_pages = len(PyPDF2.PdfReader(main_pdf).pages)
        insert_positions = {}
        
        st.write(f"Le PDF principal a {main_pages} pages")
        st.write("Choisissez après quelle page insérer chaque PDF:")
        
        for pdf in insert_files:
            col1, col2 = st.columns([1, 1])
            with col1:
                st.write(f"**{pdf.name}**")
            with col2:
                position = st.selectbox(
                    f"Insérer après la page:",
                    range(0, main_pages + 1),
                    key=f"pos_{pdf.name}",
                    format_func=lambda x: f"Page {x}" if x > 0 else "Au début"
                )
                insert_positions[pdf.name] = position
        
        # Check for multiple PDFs at same position and warn user
        position_counts = {}
        for pdf_name, position in insert_positions.items():
            if position not in position_counts:
                position_counts[position] = []
            position_counts[position].append(pdf_name)
        
        # Show warnings for multiple insertions at same position
        multiple_position_groups = {}
        for position, pdf_names in position_counts.items():
            if len(pdf_names) > 1:
                position_text = f"page {position}" if position > 0 else "début"
                st.warning(f"⚠️ Plusieurs PDFs seront insérés après la {position_text}: {', '.join(pdf_names)}")
                
                # Allow user to reorder PDFs at the same position
                st.write(f"**🔄 Réorganiser l'ordre d'insertion après la {position_text}:**")
                
                # Initialize session state for this position if not exists
                session_key = f"pdf_order_{position}"
                if session_key not in st.session_state:
                    st.session_state[session_key] = pdf_names.copy()
                
                # Create reordering interface
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.write("**Ordre actuel:**")
                    current_order = st.session_state[session_key]
                    
                    for i, pdf_name in enumerate(current_order):
                        subcol1, subcol2, subcol3, subcol4 = st.columns([0.5, 2.5, 0.5, 0.5])
                        
                        with subcol1:
                            st.write(f"{i+1}.")
                        with subcol2:
                            st.write(f"📄 {pdf_name}")
                        with subcol3:
                            if i > 0:
                                if st.button("⬆️", key=f"up_{position}_{i}", help="Monter"):
                                    # Swap with previous
                                    current_order[i], current_order[i-1] = current_order[i-1], current_order[i]
                                    st.session_state[session_key] = current_order
                                    st.rerun()
                        with subcol4:
                            if i < len(current_order) - 1:
                                if st.button("⬇️", key=f"down_{position}_{i}", help="Descendre"):
                                    # Swap with next
                                    current_order[i], current_order[i+1] = current_order[i+1], current_order[i]
                                    st.session_state[session_key] = current_order
                                    st.rerun()
                
                with col2:
                    st.write("**Actions:**")
                    if st.button("🔄 Remettre à zéro", key=f"reset_{position}"):
                        st.session_state[session_key] = pdf_names.copy()
                        st.rerun()
                
                # Store the final order
                multiple_position_groups[position] = st.session_state[session_key]
                
                # Show the final order
                st.info(f"📋 Ordre final: {' → '.join(st.session_state[session_key])}")
                st.divider()
        
        # Generate merged PDF
        if st.button("🔄 Générer le PDF fusionné", type="primary"):
            try:
                # Prepare insert PDFs dictionary
                insert_pdfs = {pdf.name: pdf for pdf in insert_files}
                positions = [insert_positions[pdf.name] for pdf in insert_files]
                
                # Merge PDFs
                merged_pdf = merge_pdfs(main_pdf, insert_pdfs, positions, multiple_position_groups)
                
                if merged_pdf is not None:
                    # Save to BytesIO
                    output_buffer = BytesIO()
                    merged_pdf.write(output_buffer)
                    output_buffer.seek(0)
                    
                    st.success("✅ PDF fusionné avec succès!")
                    
                    # Download button
                    st.download_button(
                        label="📥 Télécharger le PDF fusionné",
                        data=output_buffer.getvalue(),
                        file_name="pdf_fusionne.pdf",
                        mime="application/pdf"
                    )
                else:
                    st.error("Impossible de générer le PDF fusionné en raison d'erreurs.")
                
            except Exception as e:
                st.error(f"Erreur lors de la fusion: {str(e)}")
                
    except Exception as e:
        st.error(f"Erreur lors de la lecture du PDF principal: {str(e)}")

# Instructions
st.sidebar.header("ℹ️ Instructions")
st.sidebar.write("""
1. **Téléchargez le PDF principal** - Le document de base
2. **Ajoutez les PDFs à insérer** - Les documents à intégrer
3. **Configurez les positions** - Choisissez où insérer chaque PDF
4. **Réorganisez si nécessaire** - Utilisez ⬆️⬇️ pour changer l'ordre quand plusieurs PDFs sont à la même position
5. **Générez le résultat** - Téléchargez le PDF final

**Note:** 
- Si plusieurs PDFs sont insérés à la même position, vous pouvez personnaliser leur ordre
- Utilisez les boutons ⬆️ et ⬇️ pour réorganiser
- Un avertissement s'affiche avec les options de réorganisation
""")

st.sidebar.header("🔧 Exemple d'utilisation")
st.sidebar.write("""
**Cas simple:**
- PDF principal: rapport.pdf (10 pages)
- Insérer annexe1.pdf après la page 3
- Insérer annexe2.pdf après la page 7
- Résultat: pages 1-3, annexe1, pages 4-7, annexe2, pages 8-10

**Cas multiple avec réorganisation:**
- PDF principal: rapport.pdf (5 pages)
- Insérer doc1.pdf ET doc2.pdf après la page 2
- Choisir l'ordre: doc2 puis doc1
- Résultat: pages 1-2, doc2, doc1, pages 3-5
""")
