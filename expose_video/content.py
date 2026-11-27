A = '/mnt/user-data/attachments/4f892c08-9fb2-56f8-81d0-00589b8d9628/'
WAV = A + '929ce6ea-voiceover.wav'
IMG_SHRINE = A + '1f22684b-image.jpg'
IMG_FAT = A + '27b1933b-image.jpg'
IMG_MUS = A + 'a51bb590-image.jpg'
IMG_TAZ = A + 'a1d77fa1-image.jpg'

# (roman text, scene, lower-third label, chip label)
SENT = [
    ("Assalam o Alaikum!", 'A', None, None),
    ("Aaj dobara baat karenge Barelviyon ke ek aur aqeede ke baare mein,", 'A', None, None),
    ("jaise pehle maine saabit kiya tha ke Barelviyon ka bhi Rafzion wala aqeeda hai.", 'A', None, None),
    ("Agar aap ne wo video nahi dekhi to jaldi se wo video bhi dekh lein.", 'A', None, None),
    ("To aaj baat karte hain un ke ek naye aqeede ki.", 'A', None, None),
    ("Imam Muslim (rh), jo Ahle Sunnat ke bhi Imam hain, jin ki paidaish 206 Hijri mein hui, aur un ki kuniyat Abul Hussain thi,", 'B', "Imam Muslim  |  Sahih Muslim", None),
    ("unhon ne wo shafa'at wali ahadees ikatthi kin aur apni kitab Sahih Muslim mein likh kar awam tak pohanchayin.", 'B', "Imam Muslim  |  Sahih Muslim", None),
    ("Inhi ke zamane mein ek aur sufi buzurg thay, Abu Yazid Bastami, jin ki kuniyat Abu Yazid thi.", 'C', "Abu Yazid Bastami", None),
    ("Phir ek aur sufi buzurg, Sheikh Fariduddin Attar, jin se aaj ke Attari apni nisbat jorte hain,", 'C', "Sheikh Fariduddin Attar", None),
    ("wo apni kitab Tazkiratul Auliya mein likhte hain ke Abu Yazid se poocha gaya:", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", None),
    ("Kya tamam makhlooq Huzoor (saw) ke jhande ke neeche hogi?", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", "SAWAL"),
    ("To wo aage se kehte hain:", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", None),
    ("Tamam makhlooq, ambiya, mere jhande ke neeche honge - Nauzubillah!", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", "JAWAB"),
    ("Fariduddin Attar is ka difa karte hue kehte hain ke:", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", None),
    ("Ye to un ke munh se Nauzubillah Allah bol raha tha.", 'C', "Tazkiratul Auliya  |  Fariduddin Attar", "ATTAR KA DIFA"),
    ("Ab Barelvi kahenge ke hamare firqe ka bani to Ahmad Raza hai, hamein un ka batao.", 'D', "Ahmad Raza Khan Barelvi", None),
    ("To aao, aap ko un ka bhi batate hain.", 'D', "Ahmad Raza Khan Barelvi", None),
    ("Fatawa Razviya mein bhi un ke Aala Hazrat un ka difa karte hue yahi likhte hain ke:", 'E', "Fatawa Razviya  |  Ahmad Raza Khan", None),
    ("Nauzubillah, ye to Allah un ki zubaan se bol raha tha. Allah to har cheez par qadir hai.", 'E', "Fatawa Razviya  |  Ahmad Raza Khan", "AALA HAZRAT KA DIFA"),
    ("Ab kuch Barelvi is ka difa karenge, jaise Mufti Hanif ne bhi is ka difa kiya tha ke:", 'F', "Mufti Hanif", None),
    ("Ji, Allah hi bol raha tha un ke munh se - Nauzubillah!", 'F', "Mufti Hanif", "MUFTI HANIF KA DIFA"),
    ("Ye khud apne buzurgon ko bandh ke marwate hain.", 'G', None, None),
    ("Allah inhein bhi hidayat de aur hamein bhi - Ameen.", 'G', None, None),
]
