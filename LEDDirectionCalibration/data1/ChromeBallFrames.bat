@echo off

set input=C.mov

for %%t in (
00:00:21
00:00:27
00:00:30
00:00:34
00:00:38
00:00:42
00:00:46
00:00:50
00:00:54
00:01:04
00:01:09
00:01:13
00:01:17
00:01:22
00:01:26
00:01:31
00:01:36
00:01:39
00:01:43
00:01:47
00:01:51
00:01:56
00:02:01
00:02:04
00:02:08
00:02:14
00:02:17
00:02:22
00:02:37
) do (
    set "ts=%%t"
    setlocal enabledelayedexpansion

    rem 把冒号替换成下划线，用于文件名
    set "name=!ts::=_!"

    ffmpeg -i %input% -ss %%t -frames:v 1 output_!name!.png

    endlocal
)

pause