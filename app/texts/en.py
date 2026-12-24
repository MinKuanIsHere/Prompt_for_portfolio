"""英文文案。風險等級的名稱與描述必須與 README.md 的風險屬性表逐字相同。

"portfolio" 在投資語境會被讀成「投資組合」，指作品集時一律寫 "software portfolio"。
"""

TEXTS = {
    "boot": {
        "title": "Investment Risk Profile Assessment",
        "tagline": (
            "An illustrative tool built for educational purposes and as a software portfolio project. "
            "It is not investment advice and does not guarantee any returns."
        ),
        "noscript": "This page requires JavaScript.",
        "language": "Language",
        "log": "Conversation",
        "dock": "Your answer",
        "assistant": "Assistant: ",
        "load_failed": "Loading failed",
        "retry": "Try again",
        "data_unreachable": (
            "The questionnaire data could not be loaded. "
            "Please check your network connection and try again."
        ),
        "backend_unreachable": (
            "Could not connect to the server. Please make sure it is running and try again."
        ),
        "server_error": "The server reported an error ({status}). Please try again later.",
    },
    "ui": {
        "you": "You: ",
        "back": "Previous question",
        "restart": "Start over",
        "assess_failed": "Assessment failed",
        "intro": (
            "Hello, I am the questionnaire assistant for this risk profile assessment. "
            "I score your answers using fixed rules; this is not an AI conversation. "
            "Please answer by choosing one of the options below.\n"
            'There are {count} questions. If you choose the wrong option, press "Previous question".'
        ),
        "progress": "Question {position} of {count}",
        "last_step": "Last step",
        "level": "Your risk level: {level}",
        "score": "Total score: {score} ({level} is {min}–{max})",
        "capped": "Risk level lowered: {score_level} → {level}",
        "allocation": "Asset allocation ranges",
        "illustrative": (
            "For illustration only, not practical advice: the question scores and asset allocation "
            "percentages are illustrative values, not based on research or backtesting."
        ),
        "asset": "Asset",
        "share": "Percent",
        "amount": "Amount (NT$)",
        "disclaimer": "Disclaimer",
    },
    "questions": {
        "age": {
            "text": "What is your age?",
            "options": {
                "a": "65 or older",
                "b": "55–64",
                "c": "45–54",
                "d": "35–44",
                "e": "Under 35",
            },
        },
        "experience": {
            "text": "How many years of investment experience do you have (stocks, funds, bonds, etc.)?",
            "options": {
                "a": "No experience",
                "b": "Less than 1 year",
                "c": "1 to less than 3 years",
                "d": "3 to less than 10 years",
                "e": "10 years or more",
            },
        },
        "horizon": {
            "text": "How long until you expect to use this money?",
            "options": {
                "a": "Less than 1 year",
                "b": "1 to less than 3 years",
                "c": "3 to less than 5 years",
                "d": "5 to less than 10 years",
                "e": "10 years or more",
            },
        },
        "asset_share": {
            "text": "About what share of your available assets (deposits and investments) is this money?",
            "options": {
                "a": "More than 80%",
                "b": "More than 60%, up to 80%",
                "c": "More than 40%, up to 60%",
                "d": "More than 20%, up to 40%",
                "e": "20% or less",
            },
        },
        "goal": {
            "text": "What is your main expectation for this investment?",
            "options": {
                "a": "Preserve my principal; interest income is enough",
                "b": "A return slightly above medium-term deposit rates",
                "c": "A return above long-term deposit rates that also withstands inflation",
                "d": "A return well above the inflation rate",
                "e": "Pursue extremely high returns",
            },
        },
        "loss_tolerance": {
            "text": "What is the largest loss on this money that you could accept within one year?",
            "options": {
                "a": "I cannot accept any loss",
                "b": "Up to 5%",
                "c": "Up to 15%",
                "d": "Up to 30%",
                "e": "Even more than 30% is acceptable",
            },
        },
        "drop_reaction": {
            "text": "If your investment fell 20% in a short period, what would you most likely do?",
            "options": {
                "a": "Sell everything",
                "b": "Sell most of it",
                "c": "Sell a small part of it",
                "d": "Do nothing and keep holding",
                "e": "Buy more",
            },
        },
    },
    "amount_question": {
        "text": (
            "Would you also like the allocation percentages converted into amounts? "
            "(Optional; does not affect your score)"
        ),
        "options": {
            "none": "No, percentages are enough",
            "100000": "NT$100,000",
            "500000": "NT$500,000",
            "1000000": "NT$1,000,000",
            "5000000": "NT$5,000,000",
            "10000000": "NT$10,000,000",
        },
    },
    "risk_levels": {
        "conservative": {
            "name": "Conservative",
            "description": (
                "This means you are not willing to accept any investment risk. The financial products "
                "that suit you tend to be those whose returns come from interest income, even though "
                "interest rates may not keep up with inflation."
            ),
        },
        "stable": {
            "name": "Moderately Conservative",
            "description": (
                "This means you can accept low investment risk and hope for an expected return above "
                "medium-term deposit rates, so that your principal does not lose value to inflation."
            ),
        },
        "moderate": {
            "name": "Moderate",
            "description": (
                "This means you can accept medium investment risk and hope for an expected return above "
                "long-term deposit rates, so that your principal does not lose value to inflation. "
                "You can accept a somewhat higher degree of volatility."
            ),
        },
        "growth": {
            "name": "Growth",
            "description": (
                "This means you can accept high investment risk, with high volatility over the short, "
                "medium and long term. You hope for an expected return well above the inflation rate, "
                "and volatile investments suit you. You understand that risk and return go together, "
                "and the products that suit you are high-return and high-risk."
            ),
        },
        "aggressive": {
            "name": "Aggressive",
            "description": (
                "This means you can accept very high investment risk, with high volatility over the "
                "short, medium and long term, and you also hope for extremely generous expected returns. "
                "Extremely volatile investment products suit you. Expected volatility is extremely high, "
                "and you can accept extremely large capital losses."
            ),
        },
    },
    "assets": {
        "cash": "Cash and time deposits",
        "bonds": "Investment-grade bonds",
        "stocks": "Stocks and equity funds",
    },
    "cap_notice": {
        "single": (
            'Your total score is {score} ({score_level}), but you answered "{answer}" to "{question}" '
            'The highest risk level allowed for this answer is "{max_level}", '
            'so we have adjusted your risk profile to "{level}".'
        ),
        "multiple": (
            "Your total score is {score} ({score_level}), "
            "but {count} of your answers each set a cap on your risk level:"
        ),
        "item": '• "{question}" You answered "{answer}": capped at "{max_level}"',
        "item_applied": '• "{question}" You answered "{answer}": capped at "{max_level}" (applied)',
        "caps_differ": (
            "When the caps differ, the lowest one applies. The lowest cap comes from {answers}, "
            'so we have adjusted your risk profile to "{level}".'
        ),
        "caps_equal": (
            'These answers are all capped at "{level}", '
            'so we have adjusted your risk profile to "{level}".'
        ),
        "quoted_answer": '"{answer}"',
        "answer_separator": " and ",
    },
    "advice": {
        "summary": 'Your total score is {score}, which falls under "{level}". {description}',
        "summary_capped": (
            'Your total score is {score}, which on its own falls under "{score_level}"; '
            'based on your answers, it has been adjusted to "{level}". '
            'The following is a general description of "{level}" and may not match every one of '
            "your answers: {description}"
        ),
        "allocation": "An allocation you could use as a reference: {items}.",
        "item_separator": "; ",
        "item_none": "{asset}: no allocation",
        "item": "{asset}: {min}%–{max}%",
        "item_amount": "{asset}: {min}%–{max}% (about NT${min_amount}–{max_amount})",
    },
    "notes": {
        "experience=a": (
            "You have no investment experience yet. We suggest learning about the characteristics of "
            "each asset class first, then starting with a small amount."
        ),
        "horizon=a": (
            "You will need this money within a year. Based on this time limit, the system has limited "
            'your risk level to "Conservative", with no allocation to stocks. However, bonds can still '
            "lose money, so any amount you are certain to need should go into cash and time deposits first."
        ),
        "asset_share=a": (
            "This money makes up more than 80% of your available assets. "
            "Please set aside a sufficient emergency fund first."
        ),
        "loss_tolerance=a": (
            "You said you cannot accept any loss. Based on this absolute limit, the system has limited "
            'your risk level to "Conservative", with no allocation to stocks. However, bonds can still '
            "lose money, so please make sure you can accept that before you invest."
        ),
    },
    "errors": {
        "missing": "Not answered yet: {questions}",
        "question_separator": " / ",
        "unknown_questions": "Unknown questions: {ids}",
        "unknown_option": '{answer} is not an option for "{question}"',
        "invalid_request": "Invalid request: {problems}",
        "problem_separator": "; ",
    },
    "disclaimer": (
        "This is an illustrative tool built for educational purposes and as a software portfolio "
        "project. It does not constitute investment advice and does not guarantee any returns. "
        "Investing involves risk. Before making any decision, please carry out your own evaluation "
        "or consult a qualified professional."
    ),
}
