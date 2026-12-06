# 문장 작성

블록 설명(Explain)과 요약의 `### 맥락`, `### 목적` 에 모두 적용한다.

- 블록 설명의 첫 문장에서 변경 대상과 변경 이유를 밝힌다.
- 블록 설명은 **현재 상태, 충돌하는 요구 사항, 변경 내용, 영향 범위, 다음 작업** 순서로 기술한다.
- 한 문장에 타입 목록, 필드별 예외, 원인, 결론을 모두 포함하지 않는다.
  독자가 관계를 다시 추적해야 하는 경우에는 문장을 나눈다.
- "새 메시지 셋", "공통 계약을 줄인다" 와 같은 추상적인 표현 대신 구체적인 타입과 제거할 필드를 기재한다.
- 변경 대상이 인터페이스인지 구현 레코드인지 구분한다.
  유지되는 필드도 어느 쪽의 필드인지 밝힌다.
- "동작은 바뀌지 않는다", "수정할 필요가 없다" 와 같은 결론에는 바로 뒤에 근거를 붙인다.
- 이슈 번호와 다음 작업은 기술 설명과 분리하여 마지막에 짧게 기재한다.
- 코드 식별자는 원래 이름을 유지하고, 식별자 사이를 잇는 한국어는 자연스러운 문장으로 기술한다.
  `방향으로 줄인다`, `그대로 넣을 수 없다` 와 같이 의미를 되짚게 하는 표현은 사용하지 않는다.
- 식별자는 백틱으로 감싼다.
  뷰어가 코드 글꼴로 표시한다.

## 예시

As is: 한 문장에 너무 많은 관계가 얽혀 있고, 표현이 추상적이다.

> #38에서 `OutboundMessage` sealed interface에 넣을 새 메시지 셋(`ConversationOpened`·`MessageAck`·`MessageReject`)에는 `channel`이 없고, `MessageReject`의 `sessionId`는 선택이다. 지금 공통 계약은 모든 구현에 `sessionId`·`channel`을 요구해서 이 셋을 그대로 넣을 수 없다. 공통 계약을 모든 메시지가 실제로 갖는 `conversationId`·`publishedAt`만 남기는 방향으로 줄인다. 구현 레코드의 `sessionId`·`channel`은 그대로라 동작은 바뀌지 않고, `WebchatChannelMessageSender`는 이미 case 패턴 변수에서 `sessionId`를 꺼내므로 손대지 않는다. 다음 단계는 T2 SystemSend visibility.

To be

> #38에서는 `ConversationOpened`, `MessageAck`, `MessageReject`를 `OutboundMessage`에 추가한다.
> 세 메시지에는 `channel`이 없고, `MessageReject`의 `sessionId`는 선택 값이다.
> 현재 `OutboundMessage`는 두 필드를 모든 메시지에 요구하므로 인터페이스를 먼저 수정해야 한다.
>
> `OutboundMessage`에는 모든 메시지가 공통으로 갖는 `conversationId`와 `publishedAt`만 남긴다.
> 기존 구현 레코드의 `sessionId`와 `channel`은 유지한다.
> `WebchatChannelMessageSender`는 각 타입의 패턴 변수에서 `sessionId`를 읽고 있어 수정할 필요가 없다.
>
> 다음 작업: `SystemSend` 의 visibility 조정.
