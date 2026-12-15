"""Advisory preflight only. All values are integer USD cents."""


def check(config, estimate, spent):
    cap, threshold = config["limit"], config["approval_above"]
    if any(type(x) is not int or x < 0 for x in (estimate, spent, cap, threshold)):
        raise ValueError("Use nonnegative integer cents")
    remaining = cap - spent
    decision = "blocked" if estimate > remaining else (
        "request_approval" if estimate > threshold else "within_budget")
    return dict(decision=decision, remaining_cents=remaining, estimate_cents=estimate)
