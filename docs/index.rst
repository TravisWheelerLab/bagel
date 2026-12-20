BAGEL
=====

BAGEL (Benchmarking the Annotation of Genomic ELements) runs sequence-search
tools against a benchmark whose answers are known. For each tool it reports
how many of the planted sequences the tool found, how many false positives it
reported, and how much time and memory it used. It started at the PSSS
codeathon in September 2021.

BAGEL has three parts: a Nextflow workflow (``main.nf``), a scorer and two
other scripts in ``bin/``, and one wrapper directory per tool under
``tools/``. The source is at https://github.com/TravisWheelerLab/bagel.

.. toctree::
   :maxdepth: 2

   overview
   benchmarks
   scoring
   tools
   workflow
   adding-a-tool
