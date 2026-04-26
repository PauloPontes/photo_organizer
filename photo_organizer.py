import os
import shutil
import hashlib
import threading
import sqlite3
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
import imagehash

# Constants
SUPPORTED_FORMATS = ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp')

class PhotoOrganizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Organizador de Fotos")
        self.geometry("700x500")
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")
        
        self.input_dir = ctk.StringVar()
        self.repo_dir = ctk.StringVar()
        self.method_var = ctk.StringVar(value="Hash Exato (SHA-256)")
        
        self.db_path = "cache.db"
        self.init_db()
        
        self.setup_ui()
        
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_cache (
                filepath TEXT PRIMARY KEY,
                mtime REAL,
                hash_exact TEXT,
                hash_sim TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
    def setup_ui(self):
        # Title
        title_label = ctk.CTkLabel(self, text="Organizador de Fotos de Família", font=ctk.CTkFont(size=24, weight="bold"))
        title_label.pack(pady=20)
        
        # Input Directory Frame
        input_frame = ctk.CTkFrame(self)
        input_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(input_frame, text="Pasta de Entrada (Fotos para checar):", width=220, anchor="w").pack(side="left", padx=10)
        ctk.CTkEntry(input_frame, textvariable=self.input_dir, state="disabled", width=250).pack(side="left", padx=10)
        ctk.CTkButton(input_frame, text="Procurar...", command=self.select_input_dir, width=100).pack(side="left", padx=10)
        
        # Repo Directory Frame
        repo_frame = ctk.CTkFrame(self)
        repo_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(repo_frame, text="Repositório Central:", width=220, anchor="w").pack(side="left", padx=10)
        ctk.CTkEntry(repo_frame, textvariable=self.repo_dir, state="disabled", width=250).pack(side="left", padx=10)
        ctk.CTkButton(repo_frame, text="Procurar...", command=self.select_repo_dir, width=100).pack(side="left", padx=10)
        
        # Method Selection Frame
        method_frame = ctk.CTkFrame(self)
        method_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(method_frame, text="Método de Checagem:", width=220, anchor="w").pack(side="left", padx=10)
        method_combo = ctk.CTkComboBox(method_frame, values=["Hash Exato (SHA-256)", "Similaridade (Perceptual Hash)"], variable=self.method_var, width=250)
        method_combo.pack(side="left", padx=10)
        
        # Action Button
        self.start_button = ctk.CTkButton(self, text="Iniciar Verificação e Cópia", command=self.start_processing, height=40, font=ctk.CTkFont(weight="bold"))
        self.start_button.pack(pady=20)
        
        # Progress and Logs
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.pack(fill="x", padx=20, pady=5)
        self.progress_bar.set(0)
        
        self.log_textbox = ctk.CTkTextbox(self, height=120)
        self.log_textbox.pack(fill="both", padx=20, pady=10, expand=True)
        self.log("Aguardando configuração. O programa copiará as fotos NÃO DUPLICADAS para a pasta 'unsorted' dentro do seu Repositório Central.")
        
    def select_input_dir(self):
        folder_selected = filedialog.askdirectory(title="Selecione a pasta com as fotos para verificar")
        if folder_selected:
            self.input_dir.set(folder_selected)
            
    def select_repo_dir(self):
        folder_selected = filedialog.askdirectory(title="Selecione a pasta do repositório central")
        if folder_selected:
            self.repo_dir.set(folder_selected)
            
    def log(self, message):
        self.log_textbox.insert("end", message + "\n")
        self.log_textbox.see("end")
        
    def get_file_hash(self, filepath):
        sha256_hash = hashlib.sha256()
        try:
            with open(filepath, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            self.log(f"Erro ao ler {filepath}: {e}")
            return None

    def get_image_phash(self, filepath):
        try:
            with Image.open(filepath) as img:
                return str(imagehash.phash(img))
        except Exception as e:
            self.log(f"Erro ao analisar {filepath}: {e}")
            return None

    def get_all_images(self, directory):
        images = []
        for root, _, files in os.walk(directory):
            for file in files:
                if file.lower().endswith(SUPPORTED_FORMATS):
                    images.append(os.path.join(root, file))
        return images

    def start_processing(self):
        if not self.input_dir.get() or not self.repo_dir.get():
            self.log(">>> ERRO: Por favor, selecione as duas pastas antes de iniciar.")
            return
            
        self.start_button.configure(state="disabled")
        self.progress_bar.set(0)
        self.log_textbox.delete("1.0", "end")
        
        # Run in thread to not freeze UI
        threading.Thread(target=self.process_photos, daemon=True).start()
        
    def process_photos(self):
        input_path = self.input_dir.get()
        repo_path = self.repo_dir.get()
        method = self.method_var.get()
        use_similarity = "Similaridade" in method
        
        unsorted_dir = os.path.join(repo_path, "unsorted")
        
        self.log(f"[*] Método escolhido: {method}")
        self.log(f"[*] Iniciando escaneamento do repositório central: {repo_path} ...")
        repo_images = self.get_all_images(repo_path)
        
        # Dicionário de hashes no repositório (hash -> filepath)
        repo_hashes = set()
        
        total_repo = len(repo_images)
        cache_hits = 0
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for i, filepath in enumerate(repo_images):
            try:
                mtime = os.path.getmtime(filepath)
            except Exception:
                continue
                
            cursor.execute("SELECT mtime, hash_exact, hash_sim FROM file_cache WHERE filepath = ?", (filepath,))
            row = cursor.fetchone()
            
            h = None
            if row and row[0] == mtime:
                # Hit no cache
                if use_similarity and row[2]:
                    h = row[2]
                elif not use_similarity and row[1]:
                    h = row[1]
                    
            if h:
                cache_hits += 1
            else:
                # Calcula o hash
                h = self.get_image_phash(filepath) if use_similarity else self.get_file_hash(filepath)
                if h:
                    if row:
                        if use_similarity:
                            cursor.execute("UPDATE file_cache SET mtime=?, hash_sim=? WHERE filepath=?", (mtime, h, filepath))
                        else:
                            cursor.execute("UPDATE file_cache SET mtime=?, hash_exact=? WHERE filepath=?", (mtime, h, filepath))
                    else:
                        if use_similarity:
                            cursor.execute("INSERT INTO file_cache (filepath, mtime, hash_sim) VALUES (?, ?, ?)", (filepath, mtime, h))
                        else:
                            cursor.execute("INSERT INTO file_cache (filepath, mtime, hash_exact) VALUES (?, ?, ?)", (filepath, mtime, h))
            
            if h:
                repo_hashes.add(h)
            
            if (i + 1) % 100 == 0:
                conn.commit()
                self.log(f"Escaneando repositório: {i + 1} de {total_repo} arquivos processados...")
            
            if i % 10 == 0: # Update progress periodically
                self.progress_bar.set((i + 1) / total_repo * 0.5) # First 50% for repo scanning
        
        conn.commit()
        conn.close()
        
        self.log(f"[+] Total de arquivos escaneados no repositório: {total_repo}")
        self.log(f"[+] Arquivos carregados instantaneamente do cache: {cache_hits}")
        self.log(f"[+] Foram encontradas {len(repo_hashes)} assinaturas únicas.")
        
        self.log(f"\n[*] Escaneando pasta de entrada: {input_path} ...")
        input_images = self.get_all_images(input_path)
        total_input = len(input_images)
        
        if total_input == 0:
            self.log(">>> Nenhuma imagem suportada encontrada na pasta de entrada.")
            self.start_button.configure(state="normal")
            self.progress_bar.set(1.0)
            return

        os.makedirs(unsorted_dir, exist_ok=True)
        self.log(f"[*] Destino para fotos novas: {unsorted_dir}")
        
        copied_count = 0
        duplicate_count = 0
        
        for i, filepath in enumerate(input_images):
            filename = os.path.basename(filepath)
            h = self.get_image_phash(filepath) if use_similarity else self.get_file_hash(filepath)
            
            if h and h in repo_hashes:
                duplicate_count += 1
                self.log(f"[DUPLICADA - IGNORADA] {filename}")
            elif h:
                # É nova, copiar para unsorted
                dest_path = os.path.join(unsorted_dir, filename)
                
                # Tratar colisão de nomes
                base, ext = os.path.splitext(filename)
                counter = 1
                while os.path.exists(dest_path):
                    new_filename = f"{base}_{counter}{ext}"
                    dest_path = os.path.join(unsorted_dir, new_filename)
                    counter += 1
                
                try:
                    shutil.copy2(filepath, dest_path)
                    repo_hashes.add(h) # Adicionar ao set para evitar duplicatas dentro da própria pasta de entrada
                    copied_count += 1
                    self.log(f"[NOVA - COPIADA] {filename} -> {os.path.basename(dest_path)}")
                except Exception as e:
                    self.log(f"!!! Erro ao copiar {filename}: {e}")
            
            self.progress_bar.set(0.5 + ((i + 1) / total_input * 0.5))
            
        self.log("\n=========================")
        self.log("       RESUMO FINAL      ")
        self.log("=========================")
        self.log(f"Imagens duplicadas (já existem no repositório): {duplicate_count}")
        self.log(f"Novas imagens (copiadas para 'unsorted'): {copied_count}")
        self.log("=========================")
        
        self.start_button.configure(state="normal")
        self.progress_bar.set(1.0)

if __name__ == "__main__":
    app = PhotoOrganizerApp()
    app.mainloop()
