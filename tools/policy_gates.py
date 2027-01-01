"""Aturan tunggal (single source of truth) untuk gate persetujuan manusia.

Sebelumnya aturan "nilai apa yang berarti butuh otorisasi manusia" ditulis
ulang di beberapa tempat dengan default yang berbeda-beda, sehingga mudah
divergen. Semua modul sekarang memanggil fungsi di sini.
"""


def requires_human_authorization(value) -> bool:
    """Hanya ``False`` eksplisit yang berarti "tidak perlu review manusia".

    Nilai lain (``None``, field yang hilang, string, ``True``) dianggap butuh
    review. Dengan begitu field yang gagal terisi tidak pernah membuka jalan
    ke tiket otomatis tanpa persetujuan.
    """

    return value is not False


def ticket_status_for(authorization_required) -> str:
    """Status awal tiket berdasarkan kebutuhan otorisasi manusia."""

    if authorization_required:

        return "PENDING_APPROVAL"

    return "OPEN"
