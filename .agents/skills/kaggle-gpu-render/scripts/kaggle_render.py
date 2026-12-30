#!/usr/bin/env python3
"""Kaggle ucretsiz GPU render yardimcisi (Motion Studio).

Kimlik sadece ortam degiskenlerinden okunur, asla basilmaz/yazilmaz:
  KAGGLE_API_TOKEN (yeni, KGAT_...)  veya  KAGGLE_USERNAME + KAGGLE_KEY (eski)

Komutlar: check | prepare | push | status | output
--dry-run: API cagrisi yapmadan plan/metadata dogrular.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")


def credentials():
    """(kullanici_adi_veya_None, hazir_mi, yol) dondurur; deger basmaz."""
    if os.environ.get("KAGGLE_API_TOKEN"):
        return os.environ.get("KAGGLE_USERNAME"), True, "KAGGLE_API_TOKEN"
    user, key = os.environ.get("KAGGLE_USERNAME"), os.environ.get("KAGGLE_KEY")
    if user and key:
        return user, True, "KAGGLE_USERNAME+KAGGLE_KEY"
    return user, False, None


def require_credentials():
    user, ok, _ = credentials()
    if not ok:
        print("HATA: Kaggle anahtari ortamda yok. Aura'nin adimi: "
              "kaggle.com > Settings > API > Create New Token; "
              "anahtari Antigravity ortam/secret ayarlarina "
              "KAGGLE_API_TOKEN olarak ekle (sohbete/repoya yazma). "
              "Alternatif: KAGGLE_USERNAME + KAGGLE_KEY.", file=sys.stderr)
        sys.exit(2)
    return user


def kaggle_cli():
    exe = shutil.which("kaggle")
    if exe:
        return [exe]
    try:
        subprocess.run([sys.executable, "-m", "kaggle", "--version"],
                       capture_output=True, timeout=30)
        return [sys.executable, "-m", "kaggle"]
    except Exception:
        pass
    print("kaggle CLI yok, kuruluyor (pip install kaggle)...", file=sys.stderr)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kaggle"],
                   check=True)
    return [sys.executable, "-m", "kaggle"]


def metadata(slug, username, code_file):
    if not SLUG_RE.match(slug):
        raise SystemExit(f"HATA: gecersiz slug '{slug}' "
                         "(kucuk harf/tire, en fazla 50 karakter).")
    return {
        "id": f"{username}/{slug}",
        "title": slug,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }


def cmd_check(args):
    user, ok, yol = credentials()
    if ok:
        print(f"Kaggle kimligi hazir ({yol}); kullanici: {user or '(token icinde)'}")
    else:
        require_credentials()


def cmd_prepare(args):
    user = args.username or os.environ.get("KAGGLE_USERNAME") or "KULLANICI"
    if not os.path.isfile(args.script):
        raise SystemExit(f"HATA: script yok: {args.script}")
    os.makedirs(args.out, exist_ok=True)
    code_file = os.path.basename(args.script)
    shutil.copyfile(args.script, os.path.join(args.out, code_file))
    meta = metadata(args.slug, user, code_file)
    with open(os.path.join(args.out, "kernel-metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Hazir: {args.out}/ ({code_file} + kernel-metadata.json, "
          f"id={meta['id']}, gpu=true, private=true)")
    if user == "KULLANICI":
        print("UYARI: KAGGLE_USERNAME yok; push oncesi metadata id'sindeki "
              "KULLANICI yerine gercek Kaggle kullanici adini yaz.")


def cmd_push(args):
    if args.dry_run:
        with open(os.path.join(args.dir, "kernel-metadata.json")) as f:
            meta = json.load(f)
        assert meta["enable_gpu"] is True and meta["is_private"] is True
        assert meta["title"] == meta["id"].split("/", 1)[1]
        print(f"DRY-RUN OK: {meta['id']} gonderilirdi "
              f"(accelerator={args.accelerator}); API cagrisi yapilmadi.")
        return
    require_credentials()
    cli = kaggle_cli()
    cmd = cli + ["kernels", "push", "-p", args.dir,
                 "--accelerator", args.accelerator]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout or r.stderr).strip()[-500:])
    if r.returncode != 0 and "accelerator" in (r.stderr + r.stdout).lower():
        print("Accelerator bayragi reddedildi, bayraksiz tekrarlaniyor...",
              file=sys.stderr)
        r = subprocess.run(cli + ["kernels", "push", "-p", args.dir],
                           capture_output=True, text=True)
        print((r.stdout or r.stderr).strip()[-500:])
    sys.exit(r.returncode)


def kernel_ref(args):
    user = args.username or os.environ.get("KAGGLE_USERNAME")
    if not user:
        raise SystemExit("HATA: KAGGLE_USERNAME gerekli (slug tek basina yetmez).")
    return f"{user}/{args.slug}"


def cmd_status(args):
    require_credentials()
    r = subprocess.run(kaggle_cli() + ["kernels", "status", kernel_ref(args)],
                       capture_output=True, text=True)
    print((r.stdout or r.stderr).strip()[-500:])
    sys.exit(r.returncode)


def cmd_output(args):
    require_credentials()
    os.makedirs(args.out, exist_ok=True)
    r = subprocess.run(kaggle_cli() + ["kernels", "output", kernel_ref(args),
                                       "-p", args.out],
                       capture_output=True, text=True)
    print((r.stdout or r.stderr).strip()[-500:])
    sys.exit(r.returncode)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    q = sub.add_parser("prepare")
    q.add_argument("--slug", required=True)
    q.add_argument("--script", required=True)
    q.add_argument("--out", default=".kaggle-run")
    q.add_argument("--username")
    q.set_defaults(fn=cmd_prepare)
    q = sub.add_parser("push")
    q.add_argument("--dir", default=".kaggle-run")
    q.add_argument("--accelerator", default="NvidiaTeslaT4")
    q.add_argument("--dry-run", action="store_true")
    q.set_defaults(fn=cmd_push)
    for name, fn in (("status", cmd_status), ("output", cmd_output)):
        q = sub.add_parser(name)
        q.add_argument("--slug", required=True)
        q.add_argument("--username")
        if name == "output":
            q.add_argument("--out", default="output/kaggle")
        q.set_defaults(fn=fn)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
