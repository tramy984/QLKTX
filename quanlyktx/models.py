from django.db import models
from django.utils import timezone

class loaiphong(models.Model):
    TenLP = models.CharField(max_length=100)
    Gia = models.FloatField(default=0)

class Phong(models.Model):
    sophong = models.IntegerField(primary_key=True)  # Dùng sophong làm khóa chính
    IDloaiphong = models.ForeignKey(loaiphong, on_delete=models.CASCADE)
    sogiuong = models.IntegerField()
    sogiuongtrong = models.IntegerField()
    GioiTinh = models.CharField(max_length=10, default='Nam')  # Nam hoặc Nữ

class ttsinhvien(models.Model):
    MaSV = models.CharField(max_length=50, primary_key=True,unique=True)
    TenSV = models.CharField(max_length=200)
    LopSH = models.CharField(max_length=50)
    Khoa = models.CharField(max_length=50)
    SDT = models.CharField(max_length=10)
    Sophong = models.ForeignKey(Phong, to_field="sophong", on_delete=models.CASCADE)  # Liên kết với khóa chính sophong
    ngay_vao = models.DateField()
    Gioitinh = models.CharField(max_length=10, default='Nam')
    AnhSV = models.BinaryField(null=True, blank=True)  # Lưu dữ liệu nhị phân của ảnh

class taikhoansinhvien(models.Model):
    Username = models.CharField(max_length=100)
    Password = models.CharField(max_length=100)
    role=models.BooleanField(default=False)  # True: admin, False: sinh viên

class baocao(models.Model):
    MaSV = models.ForeignKey(ttsinhvien,to_field="MaSV", on_delete=models.CASCADE)
    Noidung = models.CharField(max_length=500)
    Ngaybaocao = models.DateTimeField(auto_now_add=True)
    Tinhtrang = models.CharField(max_length=500)
    AnhBC=models.BinaryField(null=True, blank=True)
class thongbao(models.Model):
    tieude = models.CharField(max_length=255)
    noidung = models.TextField()
    ngaygui = models.DateTimeField(default=timezone.now)

# Mô hình xemthongbao để lưu trạng thái xem của sinh viên
class xemthongbao(models.Model):
    sinhvien = models.ForeignKey('ttsinhvien', on_delete=models.CASCADE)
    thongbao = models.ForeignKey(thongbao, on_delete=models.CASCADE)
    da_xem = models.BooleanField(default=False)  # True nếu đã xem, False nếu chưa xem
    ngay_xem = models.DateTimeField(null=True, blank=True)  # Lưu thời gian xem

    class Meta:
        unique_together = ('sinhvien', 'thongbao')  # Đảm bảo mỗi sinh viên chỉ có 1 trạng thái cho mỗi thông báo
class thanhtoan(models.Model):    
    phong = models.ForeignKey(Phong, to_field="sophong", on_delete=models.CASCADE)
    ngay = models.DateField()
    so_dien_thang_truoc = models.PositiveIntegerField(null=True, blank=True)
    so_nuoc_thang_truoc = models.PositiveIntegerField(null=True, blank=True)
    so_dien = models.PositiveIntegerField()
    so_nuoc = models.PositiveIntegerField()
    anh_dien = models.ImageField(upload_to='minhchung/dien/')
    anh_nuoc = models.ImageField(upload_to='minhchung/nuoc/')


class thongtinthanhtoan(models.Model):
    thanhtoan_ref = models.ForeignKey(thanhtoan, on_delete=models.CASCADE, related_name='thanh_toan_chi_tiet')
    #thongtin.phong.sophong

    class TrangThaiThanhToan(models.IntegerChoices):
        CHUA_THANH_TOAN = 0, 'Chưa thanh toán'
        CHO_DUYET = 1, 'Chờ duyệt'
        DA_THANH_TOAN = 2, 'Đã thanh toán'

    class HinhThucThanhToan(models.TextChoices):
        TIEN_MAT = 'TM', 'Tiền mặt'
        CHUYEN_KHOAN = 'CK', 'Chuyển khoản'

    trang_thai = models.IntegerField(
        choices=TrangThaiThanhToan.choices,
        default=TrangThaiThanhToan.CHUA_THANH_TOAN
    )

    hinh_thuc_thanh_toan = models.CharField(
        max_length=2,
        choices=HinhThucThanhToan.choices,
        null=True,
        blank=True
    )

    anh_thanh_toan = models.ImageField(upload_to='minhchung/mcthanhtoan/', null=True, blank=True)

    @property
    def phong(self):
        return self.thanhtoan_ref.phong
    @property
    def thang(self):
        return self.thanhtoan_ref.ngay
class TTSVDangky(models.Model):
    MaSV = models.CharField(max_length=50, primary_key=True, unique=True)
    TenSV = models.CharField(max_length=200)
    LopSH = models.CharField(max_length=50)
    Khoa = models.CharField(max_length=50)
    SDT = models.CharField(max_length=10)
    GioiTinh = models.CharField(max_length=10, default='Nam')
    AnhSV = models.BinaryField(null=True, blank=True)  
    email=models.EmailField(max_length=100, null=True, blank=True)
    Sophong = models.ForeignKey(Phong, to_field="sophong", on_delete=models.CASCADE) 
    NgayDangKy = models.DateField(auto_now_add=True)
    Tinhtrang = models.CharField(max_length=50, default='Chưa duyệt')#đã duyệt đăng ký không chấp nhận
    Lydo=models.CharField(max_length=500, default='')#nêus bị từ chối thì phải nhập lý do
