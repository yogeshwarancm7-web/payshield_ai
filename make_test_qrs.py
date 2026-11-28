import qrcode

# 1. Generate Safe QR
qr_safe = qrcode.make("https://paytm.com")
qr_safe.save("safe_sample.png")

# 2. Generate Scam / Malicious UPI QR
qr_scam = qrcode.make("upi://pay?pa=sbi-reward-support@okaxis&pn=&am=8500")
qr_scam.save("scam_sample.png")

print("Created safe_sample.png and scam_sample.png successfully!")