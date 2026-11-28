import os
import qrcode
from PIL import Image, ImageDraw

# Create output folder
OUTPUT_DIR = "demo_samples"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def make_qr(data, filename, box_size=10, border=4):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    path = os.path.join(OUTPUT_DIR, filename)
    img.save(path)
    return img, path

# 1. Real Merchant QR (Verified Safe)
safe_payload = "upi://pay?pa=store-pos@icici&pn=Daily+Mart&am=&cu=INR&tn=Counter+Billing"
make_qr(safe_payload, "1_real_store_safe.png")

# 2. Fake Cashback Trap (Reverse-Charge Scam)
scam_cashback = "upi://pay?pa=sbi-cashback-desk@ybl&pn=SBI+Rewards&am=8500&tn=Enter+UPI+PIN+to+receive+cashback"
make_qr(scam_cashback, "2_fake_cashback_trap.png")

# 3. Phishing Credential Harvesting Link (Fake Bank Portal)
phish_url = "http://paytm-kyc-update.xyz/verify?otp=enter&cvv=true"
make_qr(phish_url, "3_phishing_gateway.png")

# 4. Multi-Hop Obfuscated Redirect Link
short_url = "http://tinyurl.com/paytm-festive-offer"
make_qr(short_url, "4_hidden_redirect_link.png")

# 5. Physically Tampered / Overlay Attack (Simulated pasted sticker over background)
def generate_tampered_qr():
    # Base stand / original background
    base_img = Image.new("RGB", (650, 750), "#e2e8f0")
    draw = ImageDraw.Draw(base_img)

    # Simulate original merchant frame
    draw.rectangle([40, 40, 610, 710], fill="#ffffff", outline="#94a3b8", width=3)
    draw.text((70, 70), "ORIGINAL MERCHANT DESK - VERIFIED", fill="#0f172a")

    # Generate the attacker's fake sticker QR
    fake_qr, _ = make_qr("upi://pay?pa=scammer99@ybl&pn=Refund+Desk&am=5000&tn=Claim", "temp_fake.png", box_size=8, border=2)
    
    # Simulate secondary physical sticker pasted over original
    sticker_w, sticker_h = fake_qr.size
    paste_x, paste_y = (650 - sticker_w) // 2, 180

    # Draw irregular sticker borders and shadow to trigger edge contour heuristics
    for offset in range(8, 0, -2):
        draw.rectangle(
            [paste_x - offset, paste_y - offset, paste_x + sticker_w + offset, paste_y + sticker_h + offset],
            outline="#475569", width=2
        )

    base_img.paste(fake_qr, (paste_x, paste_y))
    out_path = os.path.join(OUTPUT_DIR, "5_physically_tampered_sticker.png")
    base_img.save(out_path)
    
    # Cleanup temp
    if os.path.exists(os.path.join(OUTPUT_DIR, "temp_fake.png")):
        os.remove(os.path.join(OUTPUT_DIR, "temp_fake.png"))

generate_tampered_qr()

print("All sample QR codes generated successfully in 'demo_samples/' directory:")
for f in os.listdir(OUTPUT_DIR):
    print(f" - {f}")