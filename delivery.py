"""Oman delivery areas and fees, in baisa."""

# NCSI Statistical Year Book 2026, Governorate and Wilayat tables.
GOVERNORATES = (
    ('مسقط', 'Muscat', (
        ('مسقط', 'Muscat'), ('مطرح', 'Mutrah'), ('العامرات', 'Al Amrat'),
        ('بوشر', 'Bawshar'), ('السيب', 'As Seeb'), ('قريات', 'Qurayyat'),
    )),
    ('ظفار', 'Dhofar', (
        ('صلالة', 'Salalah'), ('طاقة', 'Taqah'), ('مرباط', 'Mirbat'),
        ('رخيوت', 'Rakhyut'), ('ثمريت', 'Thumrait'), ('ضلكوت', 'Dalkut'),
        ('المزيونة', 'Al Mazyunah'), ('مقشن', 'Muqshin'),
        ('شليم وجزر الحلانيات', 'Shalim and the Hallaniyat Islands'), ('سدح', 'Sadah'),
    )),
    ('مسندم', 'Musandam', (
        ('خصب', 'Khasab'), ('دباء', 'Dibba'), ('بخاء', 'Bukha'), ('مدحاء', 'Madha'),
    )),
    ('البريمي', 'Al Buraimi', (
        ('البريمي', 'Al Buraimi'), ('محضة', 'Mahdah'), ('السنينة', 'As Sunaynah'),
    )),
    ('الداخلية', 'Ad Dakhiliyah', (
        ('نزوى', 'Nizwa'), ('الجبل الأخضر', 'Jabal Al Akhdar'), ('بهلاء', 'Bahla'),
        ('منح', 'Manah'), ('الحمراء', 'Al Hamra'), ('أدم', 'Adam'),
        ('إزكي', 'Izki'), ('سمائل', 'Samail'), ('بدبد', 'Bidbid'),
    )),
    ('شمال الباطنة', 'North Al Batinah', (
        ('صحار', 'Sohar'), ('شناص', 'Shinas'), ('لوى', 'Liwa'),
        ('صحم', 'Saham'), ('الخابورة', 'Al Khaburah'), ('السويق', 'As Suwayq'),
    )),
    ('جنوب الباطنة', 'South Al Batinah', (
        ('الرستاق', 'Ar Rustaq'), ('العوابي', 'Al Awabi'), ('نخل', 'Nakhal'),
        ('وادي المعاول', 'Wadi Al Maawil'), ('بركاء', 'Barka'), ('المصنعة', 'Al Musannah'),
    )),
    ('جنوب الشرقية', 'South Ash Sharqiyah', (
        ('صور', 'Sur'), ('الكامل والوافي', 'Al Kamil Wal Wafi'),
        ('جعلان بني بو حسن', 'Jaalan Bani Bu Hassan'), ('جعلان بني بو علي', 'Jaalan Bani Bu Ali'),
        ('مصيرة', 'Masirah'),
    )),
    ('شمال الشرقية', 'North Ash Sharqiyah', (
        ('إبراء', 'Ibra'), ('المضيبي', 'Al Mudaybi'), ('بدية', 'Bidiyah'),
        ('القابل', 'Al Qabil'), ('وادي بني خالد', 'Wadi Bani Khalid'),
        ('دماء والطائيين', 'Dima Wat Tayyin'), ('سناو', 'Sinaw'),
    )),
    ('الظاهرة', 'Ad Dhahirah', (
        ('عبري', 'Ibri'), ('ينقل', 'Yanqul'), ('ضنك', 'Dank'),
    )),
    ('الوسطى', 'Al Wusta', (
        ('هيماء', 'Haima'), ('محوت', 'Mahout'), ('الدقم', 'Duqm'), ('الجازر', 'Al Jazer'),
    )),
)

STANDARD_DELIVERY_FEES = {'home': 2000, 'office': 1000}
HOME_ONLY_FEES = {
    'خصب': 3000, 'الجازر': 3000, 'مصيرة': 3000, 'الدقم': 3000, 'محوت': 3000,
    'شليم وجزر الحلانيات': 3000, 'الجبل الأخضر': 3000, 'دباء': 3000,
    'هيماء': 2000, 'ثمريت': 2000, 'المزيونة': 2000,
}
WILAYAT_FEES = {
    ar: {'home': HOME_ONLY_FEES[ar]} if ar in HOME_ONLY_FEES else STANDARD_DELIVERY_FEES
    for _, _, names in GOVERNORATES
    for ar, _ in names
}


def delivery_fee(wilayat, method):
    if not isinstance(wilayat, str) or wilayat not in WILAYAT_FEES:
        raise ValueError('اختر الولاية / Choose a wilayat')
    if method not in WILAYAT_FEES[wilayat]:
        raise ValueError('طريقة التوصيل غير متاحة لهذه الولاية / Delivery method is unavailable for this wilayat')
    return WILAYAT_FEES[wilayat][method]
