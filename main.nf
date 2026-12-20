#!/usr/bin/env nextflow
// Runs one benchmark across a list of tools, scores each tool with the shared
// scorer, and joins accuracy, run time and peak memory into one table.
// See docs/tools.rst for the tool contract.

nextflow.enable.dsl = 2

process PREPARE {
    tag "${tool}"
    cpus params.cpus

    input:
    tuple val(tool), path(tooldir), path(queries_aa), path(queries_dna), path(targets)

    output:
    tuple val(tool), path(tooldir), path('prepared'), emit: prepared
    path("${tool}.{prepare.time,version}"), emit: meta

    script:
    """
    mkdir prepared
    ${tooldir}/version > ${tool}.version
    /usr/bin/time -v -o ${tool}.prepare.time \\
        ${tooldir}/prepare ${queries_aa} ${queries_dna} ${targets} prepared ${task.cpus}
    """
}

process SEARCH {
    tag "${tool}"
    cpus params.cpus

    input:
    tuple val(tool), path(tooldir), path(prepared), path(targets)

    output:
    tuple val(tool), path(tooldir), path('searched'), emit: searched
    path("${tool}.search.time"), emit: meta

    script:
    """
    mkdir searched
    /usr/bin/time -v -o ${tool}.search.time \\
        ${tooldir}/search ${prepared} ${targets} searched ${task.cpus} ${params.emax}
    """
}

process NORMALIZE {
    tag "${tool}"
    publishDir "${params.outdir}/hits", mode: 'copy'

    input:
    tuple val(tool), path(tooldir), path(searched)

    output:
    tuple val(tool), path("${tool}.hits.tsv")

    script:
    """
    ${tooldir}/normalize ${searched} > ${tool}.hits.tsv
    """
}

process SCORE {
    tag "${tool}"
    publishDir "${params.outdir}/scores", mode: 'copy'

    input:
    tuple val(tool), path(hits), path(pos), path(tbl)

    output:
    path("${tool}.{summary,curve,annotated}.tsv")

    script:
    """
    bagel-score --pos ${pos} --tbl ${tbl} --hits ${hits} --tool ${tool} --out-prefix ${tool}
    """
}

process REPORT {
    publishDir params.outdir, mode: 'copy'

    input:
    path(pieces)

    output:
    path('results.tsv')
    path('curves.tsv')

    script:
    """
    bagel-report --dir . --results results.tsv --curves curves.tsv
    """
}

workflow {
    if (!params.benchmark || !params.tools) {
        error "usage: nextflow run main.nf --benchmark <dir>/<basename> --tools tool1,tool2 [--cpus N] [--emax X] [--outdir DIR]"
    }
    def queries_aa  = file("${params.benchmark}.AA.msa",  checkIfExists: true)
    def queries_dna = file("${params.benchmark}.DNA.msa", checkIfExists: true)
    def targets     = file("${params.benchmark}.fa",      checkIfExists: true)
    def pos         = file("${params.benchmark}.pos",     checkIfExists: true)
    def tbl         = file("${params.benchmark}.tbl",     checkIfExists: true)

    tools = Channel
        .fromList(params.tools.toString().tokenize(','))
        .map { name -> tuple(name.trim(), file("${params.tools_dir}/${name.trim()}", checkIfExists: true)) }

    PREPARE(tools.map { name, dir -> tuple(name, dir, queries_aa, queries_dna, targets) })
    SEARCH(PREPARE.out.prepared.map { name, dir, prepared -> tuple(name, dir, prepared, targets) })
    NORMALIZE(SEARCH.out.searched)
    SCORE(NORMALIZE.out.map { name, hits -> tuple(name, hits, pos, tbl) })

    REPORT(
        SCORE.out.flatten()
            .filter { f -> !f.name.endsWith('.annotated.tsv') }
            .mix(PREPARE.out.meta.flatten(), SEARCH.out.meta)
            .collect()
    )
}
