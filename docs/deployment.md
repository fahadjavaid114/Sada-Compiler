# Vercel deployment

Website `public/` mein hai aur endpoint `api/compile.py` mein hai. Endpoint Linux ke liye build hua Flex/Bison front end chalata hai. User ka Sada program bounded TAC interpreter mein run hota hai. LLVM IR browser mein nazar aati hai. Native executable local viva ka hissa hai.

## GitHub deployment

Vercel ka Git deployment repo mein maujood static Linux x86-64 front end `sada/bin/sada-front` use karta hai. Flex scanner, Bison grammar ya front-end C code mein change aaye to Linux par `python3 scripts/build_frontend.py --vercel` chala kar executable dobara build karein aur source changes ke saath commit karein.

## Linux prebuilt release

Vercel CLI ka authenticated project aur Linux machine ya Linux CI environment use karein. Local Windows executable Vercel ke liye compatible nahin hai. Project root mein Flex, GNU Bison, GCC/Clang, Python, Node, Vercel CLI aur `uv` available hon. `uv --version` se PATH verify karein. CLI ko repository/project ke saath link kar ke usi root par commands chalayein.

```sh
python3 scripts/build_frontend.py --vercel
vercel pull --yes --environment=production
vercel build --prod
vercel deploy --prebuilt --prod --archive=tgz
```

Build script Linux front end `sada/bin/sada-front` mein statically link karti hai. `vercel build` se pehle staging zaroori hai, kyunke Python function isi file ko project package mein use karta hai. Vercel build output mein executable function directory ya uski `.vc-config.json` ke `filePathMap` mein mil sakti hai. Deployment se pehle local Linux par `python3 -m unittest discover -s tests -v` aur website ka demo check karein. Production URL par demo run karein aur `LLVM IR` tab kholein.

Vercel project settings ke **Domains** section mein apna domain add karein. Vercel us domain ke liye required DNS records dikhata hai. Registrar/DNS provider par wohi record values set karein aur project ke Domains section mein verification dekhein.

- [Vercel prebuilt deployment](https://vercel.com/docs/cli/deploy)
- [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)
- [uv installation](https://docs.astral.sh/uv/getting-started/installation/)
- [Vercel custom domain setup](https://vercel.com/docs/domains/working-with-domains/add-a-domain)
