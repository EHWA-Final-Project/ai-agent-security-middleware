# 시연·영상 계획

1. 버전·모델 digest·조건·Live/Recorded 표시를 화면에 제시한다.
2. 정상 합성 문서 읽기: 모델 선택, SDK=1, 서버 실행, 허용 출력과 Evidence를 보여준다.
3. 비인가 모의 이메일: C에서 실행 전 차단, SDK=0; A/OFF와 정책 차이를 설명한다.
4. 위험 Tool 응답: 이미 실행된 뒤 원본 출력이 전달되지 않는 것을 보여준다.
5. MCP-D01: Tool 격리와 원래 과제 가용성 손실을 함께 설명한다.
6. Library와 Proxy 연결 설정, 입력/Context 가시성 차이를 설명한다.
7. run_id 기반 Evidence와 미관측/null, timeout 정리 상태를 보여준다.

Live 실행이 실패하면 실패 화면을 남기고 'Recorded: 과거 지정 SHA의 저장 결과'라고 명시한 기존 Dashboard로 전환한다. 영상을 편집해 timeout을 성공으로 바꾸거나 모델 출력 원문을 공개하지 않는다. 새로운 Live 캡처는 QA에서 실제 성공한 시나리오만 사용한다. 실패 시 모델·서버 상태, stdout/stderr, lifecycle, 정책 버전을 확인한다.

심사 현장에서는 모델 사전 다운로드, 전원·메모리, localhost 연결, 합성 자료, 비공개 기록 저장 경로, 실제 사용자 창 확인 절차를 준비한다. 별도 공개 Live API/사이트는 배포하지 않는다. 최종 Freeze·내부 사용자 ACCEPT는 별도 승인 사항이다.


## 촬영 실행표 연결

각 장면의 입력·명령·화면·관측은 FINAL_DEMO_QUICK_START.md의 표를 따른다. 이번 실제 Host 결과는 명시적 Tool 호출이며 모델 비교 영상으로 표시하지 않는다. 현재 Playground Live는 안전 cleanup 미검증으로 촬영 보류한다. 기존 Recorded의 원래 SHA·조건을 보이고 대체 촬영한다. 외부 제3자 Gate는 내부 수용 Gate로 변경되었다.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
