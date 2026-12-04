# Vercel deployment

Website `public/` mein hai aur endpoint `api/compile.py` mein hai. Endpoint Linux ke liye build hua Flex/Bison front end chalata hai. User ka Sada program bounded TAC interpreter mein run hota hai. LLVM IR browser mein nazar aati hai. Native executable local viva ka hissa hai.

## Linux prebuilt release

Vercel CLI ka authenticated project aur Linux machine ya Linux CI environment use karein. Local Windows executable Vercel ke liye compatible nahin hai. Project root mein Flex, GNU Bison, GCC/Clang, Python, Node aur Vercel CLI available hon. CLI ko repository/project ke saath link kar ke usi root par commands chalayein.

```sh
python3 scripts/build_frontend.py --vercel
vercel pull --yes --environment=production
vercel build --prod
vercel deploy --prebuilt --prod
```

Build script Linux front end `sada/bin/sada-front` mein statically link karti hai. `vercel build` se pehle staging zaroori hai, kyunke Python function isi file ko project package mein use karta hai. Deployment se pehle local Linux par `python3 -m unittest discover -s tests -v` aur website ka demo check karein. Production URL par demo run karein aur `LLVM IR` tab kholein.

Vercel project settings ke **Domains** section mein apna domain add karein. Vercel us domain ke liye required DNS records dikhata hai. Registrar/DNS provider par wohi record values set karein aur project ke Domains section mein verification dekhein.

- [Vercel prebuilt deployment](https://vercel.com/docs/cli/deploy)
- [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)
- [Vercel custom domain setup](https://vercel.com/docs/domains/working-with-domains/add-a-domain)
