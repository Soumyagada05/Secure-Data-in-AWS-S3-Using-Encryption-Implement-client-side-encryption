import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import boto3
import aws_encryption_sdk
from aws_encryption_sdk.identifiers import CommitmentPolicy
from aws_encryption_sdk.key_providers.kms import StrictAwsKmsMasterKeyProvider

class EncryptionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AWS Encryption & Upload Tool")
        self.root.geometry("650x500")
        
      
        self.style = ttk.Style()
        self.style.configure('TButton', padding=5)
        self.style.configure('TLabel', padding=5)
        
        self.create_widgets()
        
    def create_widgets(self):
        
        ttk.Label(self.root, text="File to Encrypt:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self.file_path = tk.StringVar()
        ttk.Entry(self.root, textvariable=self.file_path, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(self.root, text="Browse", command=self.browse_file).grid(row=0, column=2, padx=5)
        
       
        ttk.Label(self.root, text="KMS ARN:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.kms_arn = tk.StringVar(value="arn:aws:kms:us-east-1:703671894494:key/f32960af-462b-4d09-9f3f-41f82b24e764")
        ttk.Entry(self.root, textvariable=self.kms_arn, width=60).grid(row=1, column=1, columnspan=2, sticky="we", padx=5)
        
        
        ttk.Label(self.root, text="S3 Bucket:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.s3_bucket = tk.StringVar(value="projectbucket113")
        ttk.Entry(self.root, textvariable=self.s3_bucket).grid(row=2, column=1, columnspan=2, sticky="we", padx=5)
        
        
        ttk.Label(self.root, text="S3 Key Prefix:").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        self.s3_prefix = tk.StringVar(value="encrypted/")
        ttk.Entry(self.root, textvariable=self.s3_prefix).grid(row=3, column=1, columnspan=2, sticky="we", padx=5)
        
       
        self.logs = scrolledtext.ScrolledText(self.root, height=12, state='disabled', wrap=tk.WORD)
        self.logs.grid(row=4, column=0, columnspan=3, sticky="nsew", padx=10, pady=10)
        
        
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.grid(row=5, column=0, columnspan=3, sticky="we", padx=10)
        ttk.Button(self.root, text="Encrypt & Upload", command=self.start_process).grid(row=6, column=1, pady=10)
        
        
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(4, weight=1)
    
    def browse_file(self):
        filename = filedialog.askopenfilename()
        if filename:
            self.file_path.set(filename)
    
    def log_message(self, message):
        self.logs.configure(state='normal')
        self.logs.insert(tk.END, message + "\n")
        self.logs.see(tk.END)
        self.logs.configure(state='disabled')
    
    def start_process(self):
        if not self.file_path.get():
            messagebox.showerror("Error", "Please select a file first!")
            return
            
        self.progress.start()
        thread = threading.Thread(target=self.run_encryption, daemon=True)
        thread.start()
        self.monitor_thread(thread)
    
    def monitor_thread(self, thread):
        if thread.is_alive():
            self.root.after(100, lambda: self.monitor_thread(thread))
        else:
            self.progress.stop()
    
    def run_encryption(self):
        try:
           
            client = aws_encryption_sdk.EncryptionSDKClient(
                commitment_policy=CommitmentPolicy.REQUIRE_ENCRYPT_REQUIRE_DECRYPT
            )
            
            kms_key_provider = StrictAwsKmsMasterKeyProvider(
                key_ids=[self.kms_arn.get()]
            )
            
            self.log_message("🔐 Starting encryption process...")
            
            with open(self.file_path.get(), "rb") as infile:
                ciphertext, _ = client.encrypt(
                    source=infile,
                    key_provider=kms_key_provider,
                    encryption_context={
                        'original_file': self.file_path.get().split('/')[-1],
                        'application': 'SecureUploader'
                    }
                )
            
            self.log_message("✅ Encryption completed successfully!")
            
        
            s3_key = f"{self.s3_prefix.get()}{self.file_path.get().split('/')[-1]}.enc"
            
            self.log_message(f"☁️ Uploading to S3: {self.s3_bucket.get()}/{s3_key}")
            
            s3 = boto3.client("s3")
            s3.put_object(
                Bucket=self.s3_bucket.get(),
                Key=s3_key,
                Body=ciphertext
            )
            
            self.log_message("🚀 Upload completed successfully!")
            self.log_message(f"🔗 S3 URI: s3://{self.s3_bucket.get()}/{s3_key}")
            
        except Exception as e:
            self.log_message(f"❌ Error: {str(e)}")
            messagebox.showerror("Error", str(e))
        finally:
            self.progress.stop()

if __name__ == "__main__":
    root = tk.Tk()
    app = EncryptionApp(root)
    root.mainloop()

