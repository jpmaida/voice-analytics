from reporting.report import save_json_report
from linguistic.word_features import associate
from linguistic.text_metrics import evaluate
from visualization.linguistic_plots import timeline


def save_branch(asr,arrays,reference,path,vad_segments=None,low=.5,high=.8):
    save_json_report(asr,path/'transcription.json')
    features=associate(asr['words'],arrays,asr['duration_seconds'],vad_segments,low,high)
    save_json_report(features,path/'word_features.json')
    result=dict(transcription=str((path/'transcription.json').resolve()),word_features=str((path/'word_features.json').resolve()),text=asr['text'],inference_seconds=asr['inference_seconds'],real_time_factor=asr['real_time_factor'],configuration=asr['configuration'],versions=asr['versions'],evaluation=None)
    if reference is not None:
        evaluation=evaluate(reference,asr['text']); save_json_report(evaluation,path/'text_alignment.json'); result['evaluation']=evaluation
    result['timeline']=timeline({'ASR':asr},path/'word_timeline.png')
    return result
