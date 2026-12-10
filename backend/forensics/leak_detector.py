
import numpy as np

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer

from .text_normalizer import normalize_text

from .forensic_schema import (
    QuestionRecord,
    MatchCandidate,
    QuestionMatch,
    MatchStatus,
    LeakAnalysisReport,
)


class LeakDetector:

    TFIDF_WEIGHT = 0.70

    FUZZY_WEIGHT = 0.30

    MATCH_THRESHOLD = 0.78

    UNCERTAIN_THRESHOLD = 0.55

    MINIMUM_MARGIN = 0.07

    MIN_LEAK_SIZE = 20

    MAX_LEAK_SIZE = 90


    def __init__(
        self,
        question_bank: list[QuestionRecord]
    ):

        if not question_bank:

            raise ValueError(
                "Question bank cannot be empty."
            )

        self.question_bank = list(question_bank)

        question_ids = [
            question.question_id
            for question in self.question_bank
        ]

        if len(question_ids) != len(set(question_ids)):

            raise ValueError(
                "Duplicate question IDs detected."
            )

        self.normalized_questions = [
            normalize_text(question.text)
            for question in self.question_bank
        ]

        if any(
            len(text) < 3
            for text in self.normalized_questions
        ):

            raise ValueError(
                "Question text is too short."
            )

        self.vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5),
            lowercase=False,
            sublinear_tf=True,
            norm="l2"
        )

        self.question_matrix = (
            self.vectorizer.fit_transform(
                self.normalized_questions
            )
        )


    def match_question(
        self,
        submitted_text: str
    ) -> QuestionMatch:

        normalized = normalize_text(
            submitted_text
        )

        if not normalized:

            raise ValueError(
                "Submitted question cannot be empty."
            )

        query_vector = self.vectorizer.transform(
            [normalized]
        )

        tfidf_scores = (
            self.question_matrix @ query_vector.T
        ).toarray().ravel()

        tfidf_scores = np.clip(
            tfidf_scores,
            0.0,
            1.0
        )

        fuzzy_scores = np.array([
            fuzz.ratio(
                normalized,
                original
            ) / 100.0

            for original in self.normalized_questions
        ])

        combined_scores = (
            self.TFIDF_WEIGHT * tfidf_scores
            + self.FUZZY_WEIGHT * fuzzy_scores
        )

        ranked_indices = sorted(
            range(len(self.question_bank)),
            key=lambda index: (
                -float(combined_scores[index]),
                self.question_bank[index].question_id
            )
        )

        candidates = []

        for index in ranked_indices[:3]:

            question = self.question_bank[index]

            candidate = MatchCandidate(

                question_id=question.question_id,

                topic_id=question.topic_id,

                setter_id=question.setter_id,

                original_text=question.text,

                tfidf_score=float(
                    tfidf_scores[index]
                ),

                fuzzy_score=float(
                    fuzzy_scores[index]
                ),

                similarity_score=float(
                    np.clip(
                        combined_scores[index],
                        0.0,
                        1.0
                    )
                )
            )

            candidates.append(candidate)

        best_candidate = candidates[0]

        best_score = (
            best_candidate.similarity_score
        )

        second_score = (
            candidates[1].similarity_score
            if len(candidates) > 1
            else 0.0
        )

        margin = max(
            0.0,
            best_score - second_score
        )

        matched_id = None

        if best_score < self.UNCERTAIN_THRESHOLD:

            status = MatchStatus.UNMATCHED

            reason = (
                "No sufficiently similar question "
                "was identified in the question bank."
            )

        elif (
            best_score >= self.MATCH_THRESHOLD
            and margin >= self.MINIMUM_MARGIN
        ):

            status = MatchStatus.MATCHED

            matched_id = (
                best_candidate.question_id
            )

            reason = (
                "Strong text similarity with sufficient "
                "separation from the next candidate."
            )

        else:

            status = MatchStatus.UNCERTAIN

            reason = (
                "Similarity is weak or multiple "
                "question candidates are too close. "
                "Manual investigation is required."
            )

        return QuestionMatch(

            submitted_text=submitted_text,

            status=status,

            matched_question_id=matched_id,

            similarity_score=best_score,

            score_margin=margin,

            candidates=candidates,

            reason=reason
        )


    def analyze_leak(
        self,
        submitted_questions: list[str]
    ) -> LeakAnalysisReport:

        total = len(submitted_questions)

        if not (
            self.MIN_LEAK_SIZE
            <= total
            <= self.MAX_LEAK_SIZE
        ):

            raise ValueError(
                "Leak evidence must contain "
                "between 20 and 90 questions."
            )

        results = [

            self.match_question(text)

            for text in submitted_questions
        ]

        matched_count = sum(

            result.status == MatchStatus.MATCHED

            for result in results
        )

        uncertain_count = sum(

            result.status == MatchStatus.UNCERTAIN

            for result in results
        )

        unmatched_count = sum(

            result.status == MatchStatus.UNMATCHED

            for result in results
        )

        matched_ids = sorted({

            result.matched_question_id

            for result in results

            if result.matched_question_id is not None
        })

        return LeakAnalysisReport(

            total_questions=total,

            matched_count=matched_count,

            uncertain_count=uncertain_count,

            unmatched_count=unmatched_count,

            match_rate=round(
                matched_count / total * 100,
                2
            ),

            matched_question_ids=matched_ids,

            results=results,

            limitations=[

                "Similarity scores are not "
                "calibrated probabilities.",

                "Unmatched content may be fabricated, "
                "heavily modified or outside the bank.",

                "Text similarity does not establish "
                "the source of a leaked document.",

                "All matches require authorized review "
                "before recovery actions."
            ]
        )
