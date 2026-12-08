from .text_metrics import evaluate


def compare(original, enhanced):
    result=evaluate(original['text'],enhanced['text'])
    result['note']='Directional original-to-enhanced text disagreement; original ASR is not ground truth.'
    return result
