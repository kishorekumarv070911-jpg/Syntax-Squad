
import json

from random import Random
from time import perf_counter
from dataclasses import dataclass

from .forensic_schema import QuestionRecord

from .leak_detector import LeakDetector

from .ambiguity_engine import (
    AmbiguityEngine,
    PaperRecord,
)

from .blast_radius import BlastRadiusEngine


SEED = 2026


TOPICS = [

    "gravity|velocity|acceleration|momentum|energy|"
    "friction|pressure|density|force|motion",

    "photosynthesis|respiration|enzymes|cells|"
    "proteins|genetics|osmosis|diffusion|"
    "ecosystems|chlorophyll",

    "algorithms|recursion|arrays|trees|graphs|"
    "sorting|searching|queues|stacks|hashing",

    "routing|switching|TCP|UDP|DNS|"
    "bandwidth|latency|packets|protocols|networks",

    "databases|transactions|normalization|"
    "indexing|queries|tables|joins|schemas|"
    "constraints|relationships",

    "integration|derivatives|matrices|vectors|"
    "probability|statistics|sequences|limits|"
    "functions|equations",

    "atoms|molecules|reactions|acids|bases|"
    "solutions|elements|compounds|bonds|catalysts",

    "encryption|authentication|integrity|"
    "authorization|privacy|signatures|"
    "certificates|hashes|auditing|confidentiality",

    "scheduling|processes|threads|memory|"
    "deadlocks|paging|segmentation|buffers|"
    "resources|synchronization",

    "testing|requirements|design|maintenance|"
    "deployment|verification|validation|"
    "architecture|documentation|quality",
]


CONTEXTS = [

    "a practical laboratory experiment",

    "a classroom learning activity",

    "a controlled research environment",

    "a simulated engineering project",

    "a theoretical case study",
]


TEMPLATES = [

    "Explain the fundamental principles of {term} "
    "and describe their application in {context}.",

    "Describe the important characteristics of {term} "
    "when evaluating its performance in {context}.",

    "Compare the advantages and limitations of {term} "
    "using examples from {context}.",

    "Identify the major factors influencing {term} "
    "and explain their significance in {context}.",

    "Discuss the relationship between {term} and "
    "other related concepts observed during {context}.",

    "Evaluate the effectiveness of {term} "
    "and justify the conclusions obtained from {context}.",
]


@dataclass
class BenchmarkCase:

    name: str

    items: list[tuple[str, str | None]]

    expected_hypothesis: str | None

    expected_sources: list[str]


def make_benchmark_data(seed=SEED):

    rng = Random(seed)

    bank = []

    topics = []

    for topic_index, terms in enumerate(TOPICS):

        topic_questions = []

        for term in terms.split("|"):

            for template in TEMPLATES:

                for context in CONTEXTS:

                    index = len(bank)

                    question = QuestionRecord(

                        question_id=f"Q{index + 1:04d}",

                        topic_id=f"T{topic_index + 1:02d}",

                        setter_id=f"S{index % 40 + 1:02d}",

                        text=template.format(

                            term=term,

                            context=context
                        )
                    )

                    bank.append(question)

                    topic_questions.append(
                        question.question_id
                    )

        rng.shuffle(topic_questions)

        topics.append(topic_questions)

    bases = []

    for family in range(15):

        base = []

        for topic in topics:

            base.extend(

                topic[
                    family * 9:
                    (family + 1) * 9
                ]
            )

        bases.append(base)

    reserve = [

        topic[135:]

        for topic in topics
    ]

    papers = []

    signatures = set()

    for index in range(500):

        family = index % 15

        for attempt in range(100):

            question_ids = list(
                bases[family]
            )

            replacement_count = rng.randint(
                12,
                15
            )

            positions = [

                rng.randrange(
                    topic * 9,
                    topic * 9 + 9
                )

                for topic in range(10)
            ]

            remaining = [

                position

                for position in range(90)

                if position not in positions
            ]

            positions.extend(

                rng.sample(

                    remaining,

                    replacement_count - 10
                )
            )

            used = set(question_ids)

            for position in positions:

                topic_index = position // 9

                available = [

                    qid

                    for qid in reserve[topic_index]

                    if qid not in used
                ]

                replacement = rng.choice(
                    available
                )

                used.remove(
                    question_ids[position]
                )

                question_ids[position] = (
                    replacement
                )

                used.add(replacement)

            signature = frozenset(
                question_ids
            )

            if signature not in signatures:

                signatures.add(signature)

                break

        else:

            raise RuntimeError(
                "Unable to generate unique paper."
            )

        papers.append(

            PaperRecord(

                paper_id=f"P{index + 1:03d}",

                base_family_id=f"B{family + 1:02d}",

                question_ids=question_ids
            )
        )

    return bank, papers


def modify_question(text):

    replacements = {

        "Explain": "Clarify",

        "Describe": "Outline",

        "Compare": "Contrast",

        "Identify": "Recognize",

        "Discuss": "Examine",

        "Evaluate": "Assess",
    }

    words = text.split()

    if len(words) >= 10:

        words[0] = replacements.get(

            words[0],

            words[0]
        )

    return " ".join(words)


def make_decoys():

    subjects = [

        "ceramic pottery",

        "ancient poetry",

        "musical notation",

        "traditional weaving",

        "theatre costumes",

        "landscape painting",

        "culinary traditions",

        "historical manuscripts",

        "wooden sculpture",

        "folk instruments",
    ]

    far = [

        f"Which cultural traditions shaped {subject} "
        "throughout the nineteenth century?"

        for subject in subjects
    ]

    near = [

        f"Explain the fundamental principles of {subject} "
        "and describe their application in a practical "
        "laboratory experiment."

        for subject in subjects
    ]

    return [

        item

        for pair in zip(far, near)

        for item in pair
    ]


def make_cases(bank, papers, seed=SEED):

    rng = Random(seed)

    lookup = {

        question.question_id: question.text

        for question in bank
    }

    decoys = make_decoys()

    def sample_sources(indices, count_each):

        selected = []

        for index in indices:

            available = sorted(

                set(papers[index].question_ids)
                - set(selected)
            )

            selected.extend(

                rng.sample(
                    available,
                    count_each
                )
            )

        return selected

    def build_case(

        name,

        question_ids,

        decoy_count=0,

        edit=False,

        hypothesis=None,

        sources=None
    ):

        items = []

        for qid in question_ids:

            text = lookup[qid]

            if edit:

                text = modify_question(text)

            items.append((text, qid))

        for text in rng.sample(
            decoys,
            decoy_count
        ):

            items.append((text, None))

        rng.shuffle(items)

        return BenchmarkCase(

            name=name,

            items=items,

            expected_hypothesis=hypothesis,

            expected_sources=sources or []
        )

    setter_ids = [

        question.question_id

        for question in bank

        if question.setter_id == "S01"
    ]

    shared = sorted(

        set(papers[0].question_ids)

        & set(papers[15].question_ids)
    )

    return [

        build_case(

            "single_paper_exact",

            sample_sources([0], 20),

            hypothesis="SINGLE_PAPER",

            sources=[papers[0].paper_id]
        ),

        build_case(

            "single_paper_modified_decoys",

            sample_sources([1], 32),

            decoy_count=8,

            edit=True,

            hypothesis="SINGLE_PAPER",

            sources=[papers[1].paper_id]
        ),

        build_case(

            "two_paper_mixture",

            sample_sources([0, 1], 24),

            decoy_count=12,

            edit=True,

            hypothesis="TWO_PAPER_MIXTURE",

            sources=[

                papers[0].paper_id,

                papers[1].paper_id
            ]
        ),

        build_case(

            "three_paper_mixture",

            sample_sources([0, 1, 2], 24),

            decoy_count=18,

            edit=True,

            hypothesis="THREE_PAPER_MIXTURE",

            sources=[

                papers[0].paper_id,

                papers[1].paper_id,

                papers[2].paper_id
            ]
        ),

        build_case(

            "setter_memory",

            rng.sample(setter_ids, 24),

            decoy_count=6,

            edit=True,

            hypothesis="SETTER_MEMORY",

            sources=["S01"]
        ),

        build_case(

            "shared_base_ambiguity",

            rng.sample(shared, 20)
        ),

        build_case(

            "fabricated_content",

            [],

            decoy_count=20
        ),
    ]


def percentage(numerator, denominator):

    if not denominator:

        return None

    return round(

        numerator / denominator * 100,

        2
    )


def matching_metrics(truth, predictions):

    if len(truth) != len(predictions):

        raise ValueError(
            "Truth and prediction sizes differ."
        )

    genuine = sum(

        value is not None

        for value in truth
    )

    predicted = sum(

        value is not None

        for value in predictions
    )

    correct = sum(

        expected is not None

        and expected == actual

        for expected, actual in zip(
            truth,
            predictions
        )
    )

    wrong_ids = sum(

        expected is not None

        and actual is not None

        and expected != actual

        for expected, actual in zip(
            truth,
            predictions
        )
    )

    false_positive_decoys = sum(

        expected is None

        and actual is not None

        for expected, actual in zip(
            truth,
            predictions
        )
    )

    decoy_count = len(truth) - genuine

    return {

        "genuine_questions": genuine,

        "decoy_questions": decoy_count,

        "correct_question_ids": correct,

        "incorrect_question_ids": wrong_ids,

        "false_positive_decoys": (
            false_positive_decoys
        ),

        "precision_pct": percentage(
            correct,
            predicted
        ),

        "recall_pct": percentage(
            correct,
            genuine
        ),

        "decoy_false_positive_rate_pct": (
            percentage(
                false_positive_decoys,
                decoy_count
            )
        ),
    }


def run_benchmark():

    bank, papers = make_benchmark_data()

    cases = make_cases(bank, papers)

    started = perf_counter()

    detector = LeakDetector(bank)

    ambiguity = AmbiguityEngine(
        bank,
        papers
    )

    blast_radius = BlastRadiusEngine(
        papers
    )

    initialization_seconds = round(

        perf_counter() - started,

        4
    )

    results = []

    all_truth = []

    all_predictions = []

    for case in cases:

        submitted = [

            text

            for text, _ in case.items
        ]

        truth = [

            qid

            for _, qid in case.items
        ]

        started = perf_counter()

        leak = detector.analyze_leak(
            submitted
        )

        attribution = ambiguity.analyze(
            leak
        )

        exposure = blast_radius.analyze(
            leak
        )

        elapsed = round(

            perf_counter() - started,

            4
        )

        predictions = [

            result.matched_question_id

            for result in leak.results
        ]

        all_truth.extend(truth)

        all_predictions.extend(predictions)

        true_ids = {

            qid for qid in truth

            if qid is not None
        }

        true_papers = {

            paper.paper_id

            for paper in papers

            if true_ids.intersection(
                paper.question_ids
            )
        }

        predicted_papers = {

            paper.paper_id

            for paper in exposure.paper_exposures
        }

        union = (
            true_papers | predicted_papers
        )

        intersection = (
            true_papers & predicted_papers
        )

        top = (

            attribution.top_candidates[0]

            if attribution.top_candidates

            else None
        )

        source_match = None

        if case.expected_hypothesis is not None:

            source_match = (

                top is not None

                and top.hypothesis
                == case.expected_hypothesis

                and set(top.source_ids)
                == set(case.expected_sources)
            )

        results.append({

            "scenario": case.name,

            "submitted_questions": len(submitted),

            "matching": matching_metrics(
                truth,
                predictions
            ),

            "uncertain_questions": (
                leak.uncertain_count
            ),

            "attribution_verdict": (
                attribution.verdict
            ),

            "top_hypothesis": (
                top.hypothesis if top else None
            ),

            "source_top_matches_truth": source_match,

            "mixture_search_limited": (
                attribution.search_limited
            ),

            "expected_affected_papers": len(
                true_papers
            ),

            "predicted_affected_papers": len(
                predicted_papers
            ),

            "exposure_jaccard_pct": (

                percentage(
                    len(intersection),
                    len(union)
                )

                if union else 100.0
            ),

            "recovery_inputs_without_review": len(
                exposure.phoenix_question_ids
            ),

            "analysis_seconds": elapsed
        })

    return {

        "seed": SEED,

        "question_bank_size": len(bank),

        "paper_count": len(papers),

        "scenario_count": len(cases),

        "total_submitted_questions": len(
            all_truth
        ),

        "initialization_seconds": (
            initialization_seconds
        ),

        "overall_matching": matching_metrics(

            all_truth,

            all_predictions
        ),

        "total_analysis_seconds": round(

            sum(

                result["analysis_seconds"]

                for result in results
            ),

            4
        ),

        "scenarios": results,

        "limitations": [

            "Independent synthetic benchmark.",

            "Not actual Student 1 generated papers.",

            "Synthetic templates include similar wording.",

            "Word edits use one controlled substitution.",

            "No independent real-world accuracy validation.",

            "Source support scores are not probabilities.",

            "Paper fairness and setter limits are not validated.",

            "Repeated questions across scenarios are possible.",

            "Null metrics have no applicable denominator."
        ]
    }


if __name__ == "__main__":

    print(

        json.dumps(

            run_benchmark(),

            indent=2
        )
    )
